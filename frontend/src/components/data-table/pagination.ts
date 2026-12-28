export function getVisiblePageNumbers(
  currentPage: number,
  totalPages: number,
  maxVisible = 4,
): number[] {
  if (totalPages <= 0) return [];
  const count = Math.min(totalPages, maxVisible);
  const half = Math.floor(count / 2);
  let start = Math.max(1, currentPage - half);
  const end = Math.min(totalPages, start + count - 1);
  start = Math.max(1, end - count + 1);

  const pages: number[] = [];
  for (let p = start; p <= end; p += 1) {
    pages.push(p);
  }
  return pages;
}
