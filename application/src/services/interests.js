import { supabase } from './supabase';

function makeRequestId() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (char) => {
    const random = Math.floor(Math.random() * 16);
    return (char === 'x' ? random : (random & 0x3) | 0x8).toString(16);
  });
}

export async function submitInterest(input) {
  const { data, error } = await supabase.functions.invoke('submit-interest', {
    body: { ...input, request_id: makeRequestId() },
  });
  if (error) throw new Error(data?.error || 'Kunne ikke sende din interesse. Prøv igen om lidt.');
  if (!data?.success) throw new Error(data?.error || 'Kunne ikke sende din interesse.');
  return data;
}
