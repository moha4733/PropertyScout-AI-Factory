function getSeatAvailability(samlede, optagede) {
  if (!Number.isInteger(samlede) || !Number.isInteger(optagede)) {
    return { total: 0, taken: 0, free: 0, status: 'unknown', label: 'Ikke oplyst' };
  }

  const total = Math.max(0, samlede);
  const taken = Math.min(total, Math.max(0, optagede));
  const free = total - taken;

  if (free === 0) {
    return { total, taken, free, status: 'full', label: 'Fuldtegnet' };
  }

  const status = free <= 2 ? 'few' : 'open';
  const label = `${free} af ${total} ${free === 1 ? 'ledig' : 'ledige'}`;
  return { total, taken, free, status, label };
}

exports.getSeatAvailability = getSeatAvailability;
