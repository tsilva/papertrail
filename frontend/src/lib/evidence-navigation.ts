export type EvidenceLine = { id: string; documents: string[] };
export type EvidenceDirection = -1 | 1;
export type EvidencePager = {
  documentIndex: number;
  documentCount: number;
  hasPrevious: boolean;
  hasNext: boolean;
  onboundary: (direction: EvidenceDirection) => void;
};

// The caller supplies displayed row order, including rows without documents.
export function adjacentEvidence(lines: EvidenceLine[], lineId: string, documentId: string, direction: EvidenceDirection) {
  const lineIndex = lines.findIndex(line => line.id === lineId);
  if (lineIndex < 0) return;
  const line = lines[lineIndex];
  const documentIndex = line.documents.indexOf(documentId);
  const nextIndex = documentIndex + direction;
  if (documentIndex >= 0 && nextIndex >= 0 && nextIndex < line.documents.length) {
    return { lineId, documentId: line.documents[nextIndex] };
  }
  const next = lines[lineIndex + direction];
  if (!next) return;
  return { lineId: next.id, documentId: (direction > 0 ? next.documents[0] : next.documents.at(-1)) || '' };
}

export function adjacentPage(page: number, pages: number, direction: EvidenceDirection): number | undefined {
  const next = page + direction;
  return next >= 0 && next < pages ? next : undefined;
}
