"use client";

import { useEffect, useMemo, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";

pdfjs.GlobalWorkerOptions.workerSrc = `https://unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;

type Props = { data: ArrayBuffer };

/**
 * Full-document PDF.js viewer: all pages, text selection, annotations, scroll.
 */
export function AdminPdfViewer({ data }: Props) {
  const [numPages, setNumPages] = useState(0);
  const [width, setWidth] = useState(880);

  const file = useMemo(() => ({ data: new Uint8Array(data) }), [data]);

  useEffect(() => {
    const onResize = () => setWidth(Math.min(920, Math.max(300, window.innerWidth - 56)));
    onResize();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  return (
    <div className="max-h-[85vh] overflow-y-auto rounded-2xl border border-lavender-100 bg-lavender-50/60 p-3">
      <Document
        file={file}
        onLoadSuccess={({ numPages: n }) => setNumPages(n)}
        loading={<p className="p-6 text-center text-sm font-medium text-ink-muted">Loading PDF viewer…</p>}
        error={<p className="p-6 text-center text-sm font-medium text-rose-700">Could not open this PDF in the viewer.</p>}
        className="flex flex-col items-center gap-4"
      >
        {numPages > 0 &&
          Array.from({ length: numPages }, (_, i) => (
            <div
              key={i + 1}
              className="overflow-hidden rounded-xl border border-lavender-200 bg-white shadow-bubble"
            >
              <Page pageNumber={i + 1} width={width} renderTextLayer renderAnnotationLayer />
            </div>
          ))}
      </Document>
    </div>
  );
}
