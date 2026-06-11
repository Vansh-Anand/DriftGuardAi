export const formatSimilarity = (value) => {
  if (value === null || value === undefined) return '—';
  const pct = value <= 1 ? value * 100 : value; // handle both 0.8 and 80 inputs
  return pct.toFixed(1) + '%';
};

export const formatScore = formatSimilarity; // Alias for other scores

export const formatCI = (lower, upper) =>
  `[${(lower * 100).toFixed(1)}%, ${(upper * 100).toFixed(1)}%]`;

export const formatContradiction = (value) =>
  value !== null && value !== undefined ? (value * 100).toFixed(1) + '%' : '—';
