const kronerFormatter = new Intl.NumberFormat('da-DK', {
  maximumFractionDigits: 0,
  signDisplay: 'negative',
});

function formatPrice(price) {
  if (!Number.isFinite(price)) {
    return '';
  }

  return `${kronerFormatter.format(price)} kr.`;
}

exports.formatPrice = formatPrice;
