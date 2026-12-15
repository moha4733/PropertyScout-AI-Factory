import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (body: Record<string, unknown>, status = 200) => new Response(JSON.stringify(body), {
  status, headers: { ...corsHeaders, 'Content-Type': 'application/json' },
});

const escapeHtml = (value: string) => value.replace(/[&<>"']/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]!));

function htmlEmail(data: { name: string; property: string; address: string; amount: string; returnRange: string; imageUrl: string; imageAlt: string }) {
  const { name, property, address, amount, returnRange, imageUrl, imageAlt } = data;
  const image = imageUrl ? `<img class="property-img" src="${escapeHtml(imageUrl)}" alt="${escapeHtml(imageAlt)}" />` : '';
  return `<!doctype html><html lang="da"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="x-apple-disable-message-reformatting"><title>Tak for din interesse</title>
  <style>body{margin:0;padding:0;background:#f7f5f0;color:#102d42;font-family:Arial,Helvetica,sans-serif}.wrap{width:100%;padding:28px 12px}.card{max-width:620px;margin:0 auto;background:#fff;border:1px solid #e4e0d7;border-radius:12px;overflow:hidden}.inner{padding:30px 34px}.brand{font-size:20px;font-weight:700;letter-spacing:-.4px;color:#102d42;text-decoration:none}.mark{display:inline-block;width:25px;height:23px;margin-right:9px;vertical-align:middle}.title{font-size:30px;line-height:1.2;font-weight:600;margin:24px 0 12px}.copy{font-size:16px;line-height:1.65;color:#40545c}.property-img{display:block;width:100%;height:auto;max-height:340px;object-fit:cover}.details{background:#f7f5f0;border-radius:8px;padding:18px;margin:20px 0}.detail-label{font-size:11px;letter-spacing:1px;color:#527f7b;font-weight:700;margin:0 0 6px}.detail-value{font-size:16px;line-height:1.5;color:#102d42;margin:0 0 16px}.detail-value:last-child{margin-bottom:0}.foot{border-top:1px solid #e4e0d7;background:#fbfaf7;padding:22px 34px;color:#586970;font-size:12px;line-height:1.6}@media(max-width:480px){.wrap{padding:12px 8px}.inner{padding:24px 20px}.foot{padding:20px}.title{font-size:26px}.property-img{max-height:250px}}</style></head>
  <body><div class="wrap"><div class="card"><div class="inner"><div class="brand"><svg class="mark" viewBox="0 0 30 30" aria-hidden="true"><path d="M4 13 15 2l11 11" fill="none" stroke="#527f7b" stroke-width="2"/><path d="M6 12v15h18V12" fill="#f7f5f0" stroke="#102d42" stroke-width="1.7"/><path d="M10 16h3v4h-3zm7 0h3v4h-3zm-7 6h3v5h-3zm7 0h3v5h-3z" fill="#527f7b"/></svg>PropertyScout</div>
  <h1 class="title">Tak for din interesse!</h1><p class="copy">Hej ${escapeHtml(name)},</p><p class="copy">Tak for din interesse i boligprojektet. Vi har modtaget din henvendelse og kontakter dig snarest for at fortælle mere.</p></div>
  ${image}
  <div class="inner"><div class="details"><p class="detail-label">BOLIGPROJEKT</p><p class="detail-value"><strong>${escapeHtml(property)}</strong><br>${escapeHtml(address)}</p><p class="detail-label">INVESTERING FRA</p><p class="detail-value">${escapeHtml(amount)}</p><p class="detail-label">FORVENTET AFKAST</p><p class="detail-value">${escapeHtml(returnRange)}</p></div>
  <p class="copy">Din interessetilkendegivelse er uforpligtende og indebærer ikke en investering eller aftale.</p><p class="copy">Vi glæder os til at tale med dig.</p><p class="copy">Venlig hilsen<br><strong>PropertyScout</strong></p></div>
  <div class="foot"><strong>PropertyScout</strong><br>Gode boliger. Klarere overblik.<br>Denne e-mail er en kvittering for din interessetilkendegivelse. Afkast er vejledende og ikke garanteret.</div></div></div></body></html>`;
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: corsHeaders });
  if (req.method !== 'POST') return json({ error: 'Metoden understøttes ikke.' }, 405);

  const supabaseUrl = Deno.env.get('SUPABASE_URL');
  const serviceKey = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY');
  const resendKey = Deno.env.get('RESEND_API_KEY');
  const from = Deno.env.get('EMAIL_FROM');
  if (!supabaseUrl || !serviceKey || !resendKey || !from) {
    console.error('Mangler serverkonfiguration til submit-interest.');
    return json({ error: 'Tjenesten er midlertidigt utilgængelig.' }, 500);
  }

  let body: Record<string, unknown>;
  try { body = await req.json(); } catch { return json({ error: 'Ugyldige data.' }, 400); }
  const name = typeof body.navn === 'string' ? body.navn.trim() : '';
  const email = typeof body.email === 'string' ? body.email.trim().toLowerCase() : '';
  const phone = typeof body.telefon === 'string' ? body.telefon.trim() : '';
  const propertyId = typeof body.ejendom_id === 'string' ? body.ejendom_id : '';
  const requestId = typeof body.request_id === 'string' ? body.request_id : '';
  if (name.length < 2 || name.length > 120 || /[<>\r\n]/.test(name)) return json({ error: 'Indtast venligst dit navn (2–120 tegn).' }, 400);
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return json({ error: 'Indtast venligst en gyldig e-mailadresse.' }, 400);
  if (phone.length > 40 || /[<>\r\n]/.test(phone)) return json({ error: 'Telefonnummeret er ugyldigt.' }, 400);
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(requestId)) return json({ error: 'Ugyldig indsendelse.' }, 400);
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(propertyId)) return json({ error: 'Det valgte boligprojekt er ugyldigt.' }, 400);

  const supabase = createClient(supabaseUrl, serviceKey, { auth: { persistSession: false } });
  const ip = req.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'unknown';
  const ipDigest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(ip));
  const ipHash = Array.from(new Uint8Array(ipDigest), (b) => b.toString(16).padStart(2, '0')).join('');
  const { data: allowed, error: limitError } = await supabase.rpc('check_interest_rate_limit', { p_ip_hash: ipHash });
  if (limitError) { console.error('Rate limit kunne ikke kontrolleres:', limitError.message); return json({ error: 'Vi kunne ikke behandle din henvendelse lige nu.' }, 503); }
  if (!allowed) return json({ error: 'Du har sendt flere henvendelser end tilladt. Prøv igen senere.' }, 429);

  const { data: property, error: propertyError } = await supabase.from('EJENDOM').select('id,navn,adresse,investeringsbeloeb_dkk,afkast_min_pct,afkast_max_pct').eq('id', propertyId).maybeSingle();
  if (propertyError || !property) return json({ error: 'Boligprojektet blev ikke fundet.' }, 404);

  const { data: inserted, error: insertError } = await supabase.from('INTERESSETILKENDEGIVELSE').insert({
    ejendom_id: propertyId, navn: name, email, telefon: phone || null, request_id: requestId,
  }).select('id').single();
  if (insertError) {
    if (insertError.code === '23505') return json({ success: true, message: 'Henvendelsen er allerede modtaget.' });
    console.error('Kunne ikke gemme interessetilkendegivelse:', insertError.message);
    return json({ error: 'Din henvendelse kunne ikke gemmes. Prøv igen.' }, 500);
  }

  const { data: media } = await supabase.from('EJENDOMSMEDIE').select('filsti,alternativ_tekst').eq('ejendom_id', propertyId).eq('type', 'foto').eq('fase', 'efter').order('sortering', { ascending: true, nullsFirst: false }).limit(1).maybeSingle();
  let imageUrl = '';
  if (media?.filsti) {
    if (/^https:\/\//i.test(media.filsti)) imageUrl = media.filsti;
    else imageUrl = supabase.storage.from('ejendomsmedier').getPublicUrl(media.filsti).data.publicUrl;
  }
  let emailSent = false;
  let mailError = '';
  try {
    const formatDkk = (value: number | null) => value == null ? 'Ikke oplyst' : new Intl.NumberFormat('da-DK', { style: 'currency', currency: 'DKK', maximumFractionDigits: 0 }).format(value);
    const pct = [property.afkast_min_pct, property.afkast_max_pct].filter((v) => v != null);
    const returnRange = pct.length === 2 ? `${pct[0]}–${pct[1]} %` : pct.length === 1 ? `${pct[0]} %` : 'Ikke oplyst';
    const html = htmlEmail({ name, property: property.navn || 'Boligprojekt', address: property.adresse || 'Adresse ikke oplyst', amount: formatDkk(property.investeringsbeloeb_dkk), returnRange, imageUrl, imageAlt: media?.alternativ_tekst || property.navn || 'Boligprojekt' });
    const response = await fetch('https://api.resend.com/emails', {
      method: 'POST', headers: { Authorization: `Bearer ${resendKey}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ from, to: [email], subject: 'Tak for din interesse! – PropertyScout', html }),
    });
    if (!response.ok) throw new Error(`Resend HTTP ${response.status}: ${(await response.text()).slice(0, 500)}`);
    emailSent = true;
  } catch (error) {
    mailError = error instanceof Error ? error.message : 'Ukendt e-mailfejl';
    console.error('E-mail kunne ikke sendes for interesse', inserted.id, mailError);
  }

  const { error: statusError } = await supabase.from('INTERESSETILKENDEGIVELSE').update({ investor_mailstatus: emailSent ? 'sendt' : 'fejlet' }).eq('id', inserted.id);
  if (statusError) console.error('Mailstatus kunne ikke opdateres:', statusError.message);
  return json({ success: true, saved: true, email_sent: emailSent, message: emailSent ? 'Tak for din interesse!' : 'Din interesse er gemt. Vi kontakter dig snarest.' });
});
