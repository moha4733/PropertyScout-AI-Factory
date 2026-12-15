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

function formatPriceRange(min, max) {
  const minPrice = formatPrice(min);
  const maxPrice = formatPrice(max);

  if (!minPrice || !maxPrice) {
    return '';
  }

  if (minPrice === maxPrice) {
    return minPrice;
  }

  return min > max ? `${maxPrice} – ${minPrice}` : `${minPrice} – ${maxPrice}`;
}

exports.formatPriceRange = formatPriceRange;
