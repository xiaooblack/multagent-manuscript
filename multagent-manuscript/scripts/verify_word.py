"""Verify a DOCX with real Microsoft Word (read-only) and optionally render paragraphs to PNG.

Requirements: Windows + Microsoft Word + pywin32. All other skill scripts are
cross-platform (only lxml is required there).

Usage:
  python verify_word.py --docx <file.docx>
  python verify_word.py --docx <file.docx> --anchors "Figure 4a shows;In the vertical component" --render-dir <dir>

Safety rules implemented here (learned the hard way):
- Opens documents ReadOnly and always closes them in finally blocks, then quits Word.
- Never force-kills Word processes (force-killing can poison Word's crash-recovery
  registry entries and make later opens hang on a hidden confirmation dialog).
- Uses native Word Find to locate paragraphs instead of iterating all paragraphs.
- Does NOT depend on Word's PDF export filter (unreliable on some machines).
  It renders vector EMF images through the clipboard and converts to PNG with GDI+.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import gc
import os
import time

try:
    import win32com.client
except ImportError as exc:
    raise SystemExit('pywin32 is required for Word verification: pip install pywin32')


CF_ENHMETAFILE = 14


def render_anchors_to_emf(docx_path, anchors, render_dir):
    """Open docx read-only, report statistics, and save selected paragraphs as EMF."""
    app = win32com.client.DispatchEx('Word.Application')
    app.Visible = False
    app.DisplayAlerts = 0
    doc = None
    emf_paths = []
    u32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    try:
        doc = app.Documents.Open(docx_path, ReadOnly=True, AddToRecentFiles=False)
        print('Opened OK:', docx_path)
        ole = 0
        for i in range(1, doc.InlineShapes.Count + 1):
            try:
                if doc.InlineShapes(i).Type == 1:
                    ole += 1
            except Exception:
                pass
        print(f'Pages={doc.ComputeStatistics(2)}, Words={doc.ComputeStatistics(0)}, '
              f'InlineShapes={doc.InlineShapes.Count} (OLE type1={ole}), '
              f'OMaths={doc.OMaths.Count}, Hyperlinks={doc.Hyperlinks.Count}, '
              f'Comments={doc.Comments.Count}, Revisions={doc.Revisions.Count}')
        os.makedirs(render_dir, exist_ok=True)
        for idx, anchor in enumerate(anchors, start=1):
            for attempt in range(4):
                fr = doc.Content.Duplicate
                fc = fr.Find
                fc.Text = anchor
                fc.Forward = True
                if not fc.Execute():
                    print(f'Anchor not found: {anchor}')
                    break
                fr.Paragraphs(1).Range.CopyAsPicture()
                time.sleep(1.0)
                u32.OpenClipboard(None)
                try:
                    hemf = u32.GetClipboardData(CF_ENHMETAFILE)
                    if hemf:
                        dst = os.path.join(render_dir, f'paragraph_{idx:02d}.emf')
                        if os.path.exists(dst):
                            os.remove(dst)
                        hnew = gdi32.CopyEnhMetaFileW(hemf, ctypes.c_wchar_p(dst))
                        if hnew:
                            gdi32.DeleteEnhMetaFile(hnew)
                            emf_paths.append(dst)
                            print('Saved EMF:', dst)
                            break
                finally:
                    u32.CloseClipboard()
                time.sleep(0.8)
            else:
                print(f'Could not capture paragraph image after retries: {anchor}')
    finally:
        if doc is not None:
            try:
                doc.Close(False)
            except Exception:
                pass
        try:
            app.Quit()
        except Exception:
            pass
        doc = None
        app = None
        gc.collect()
    return emf_paths


class GdiplusStartupInput(ctypes.Structure):
    _fields_ = [('GdiplusVersion', wt.UINT), ('DebugEventCallback', ctypes.c_void_p),
                ('SuppressBackgroundThread', wt.BOOL), ('SuppressExternalCodecs', wt.BOOL)]


class CLSID(ctypes.Structure):
    _fields_ = [('Data1', wt.ULONG), ('Data2', wt.USHORT), ('Data3', wt.USHORT), ('Data4', ctypes.c_ubyte * 8)]


def emf_to_png(emf_paths, scale=1.5):
    """Render EMF files to PNG with Windows GDI+ (no PDF filter or Office needed)."""
    gp = ctypes.windll.gdiplus
    token = ctypes.c_size_t(0)
    inp = GdiplusStartupInput(1, None, False, False)
    gp.GdiplusStartup(ctypes.byref(token), ctypes.byref(inp), None)
    png_clsid = CLSID(0x557CF406, 0x1A04, 0x11D3,
                      (ctypes.c_ubyte * 8)(0x9A, 0x73, 0x00, 0x00, 0xF8, 0x1E, 0xF3, 0x2E))
    try:
        for emf_path in emf_paths:
            img = ctypes.c_void_p()
            if gp.GdipLoadImageFromFile(ctypes.c_wchar_p(emf_path), ctypes.byref(img)) != 0:
                print('Failed to load EMF:', emf_path)
                continue
            w = wt.UINT()
            h = wt.UINT()
            gp.GdipGetImageWidth(img, ctypes.byref(w))
            gp.GdipGetImageHeight(img, ctypes.byref(h))
            W, H = max(1, int(w.value * scale)), max(1, int(h.value * scale))
            bmp = ctypes.c_void_p()
            gp.GdipCreateBitmapFromScan0(W, H, 0, 0x26200A, None, ctypes.byref(bmp))
            gfx = ctypes.c_void_p()
            gp.GdipGetImageGraphicsContext(bmp, ctypes.byref(gfx))
            gp.GdipGraphicsClear(gfx, 0xFFFFFFFF)
            gp.GdipSetInterpolationMode(gfx, 7)
            gp.GdipDrawImageRect(gfx, img, ctypes.c_float(0), ctypes.c_float(0), ctypes.c_float(W), ctypes.c_float(H))
            out_png = emf_path[:-4] + '.png'
            status = gp.GdipSaveImageToFile(bmp, ctypes.c_wchar_p(out_png), ctypes.byref(png_clsid), None)
            print(f'PNG saved ({status}):', out_png)
            gp.GdipDeleteGraphics(gfx)
            gp.GdipDisposeImage(bmp)
            gp.GdipDisposeImage(img)
    finally:
        gp.GdiplusShutdown(token)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--docx', required=True)
    ap.add_argument('--anchors', default='', help='Semicolon-separated paragraph anchors to render as PNG')
    ap.add_argument('--render-dir', default=os.path.join(os.environ.get('TEMP', '.'), 'docx_polish_render'))
    ap.add_argument('--sup-sample', default='-9', help='Text that should be found with Font.Superscript=True (empty string to skip)')
    args = ap.parse_args()

    path = os.path.abspath(args.docx)
    anchors = [a.strip() for a in args.anchors.split(';') if a.strip()]

    if anchors:
        emfs = render_anchors_to_emf(path, anchors, args.render_dir)
        if emfs:
            emf_to_png(emfs)
            print('Rendering directory:', args.render_dir)
    else:
        app = win32com.client.DispatchEx('Word.Application')
        app.Visible = False
        app.DisplayAlerts = 0
        doc = None
        try:
            doc = app.Documents.Open(path, ReadOnly=True, AddToRecentFiles=False)
            ole = 0
            for i in range(1, doc.InlineShapes.Count + 1):
                try:
                    if doc.InlineShapes(i).Type == 1:
                        ole += 1
                except Exception:
                    pass
            print(f'Opened OK: {path}')
            print(f'Pages={doc.ComputeStatistics(2)}, Words={doc.ComputeStatistics(0)}, '
                  f'InlineShapes={doc.InlineShapes.Count} (OLE type1={ole}), '
                  f'OMaths={doc.OMaths.Count}, Hyperlinks={doc.Hyperlinks.Count}, '
                  f'Comments={doc.Comments.Count}, Revisions={doc.Revisions.Count}')
            if args.sup_sample:
                fr = doc.Content.Duplicate
                fc = fr.Find
                fc.ClearFormatting()
                fc.Text = args.sup_sample
                fc.Font.Superscript = True
                fc.Forward = True
                fc.Wrap = 0
                print(f'Superscript sample {args.sup_sample!r} found:', bool(fc.Execute()))
        finally:
            if doc is not None:
                try:
                    doc.Close(False)
                except Exception:
                    pass
            try:
                app.Quit()
            except Exception:
                pass
            doc = None
            app = None
            gc.collect()

    lock_name = '~$' + os.path.basename(path)[2:]
    lock_path = os.path.join(os.path.dirname(path), lock_name)
    if os.path.exists(lock_path):
        print('NOTE: a Word lock file remains:', lock_path)
        print('Close any Word window that still holds this document. Do NOT force-kill Word, '
              'as force-killing can create crash-recovery prompts for this file.')


if __name__ == '__main__':
    main()
