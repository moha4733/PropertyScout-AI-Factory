const { formatPhone } = require('./formatPhone');

function validateOptionalPhone(text) {
  if (typeof text === 'string') {
    if (text.trim() === '') {
      return { ok: true, value: '', error: '' };
    }

    const value = formatPhone(text);
    if (value) {
      return { ok: true, value, error: '' };
    }
  }

  return {
    ok: false,
    value: '',
    error: 'Telefonnummeret er ikke gyldigt. Brug 8 cifre, evt. med +45.',
  };
}

exports.validateOptionalPhone = validateOptionalPhone;
