function formatPhone(phone) {
  if (typeof phone !== 'string') {
    return '';
  }

  const match = /^(?:(?:\+45|0045)[ .-]*)?(\d(?:[ .-]*\d){7})$/.exec(phone.trim());
  if (!match) {
    return '';
  }

  return match[1].replace(/[ .-]/g, '').match(/\d{2}/g).join(' ');
}

exports.formatPhone = formatPhone;
