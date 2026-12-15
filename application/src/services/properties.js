import { supabase } from './supabase';

// Henter alle ejendomme til kortet.
export async function getProperties() {
  const { data, error } = await supabase
    .from('EJENDOM')
    .select(`
      id,
      navn,
      adresse,
      beskrivelse,
      breddegrad,
      laengdegrad,
      investeringsbeloeb_dkk,
      afkast_min_pct,
      afkast_max_pct,
      samlede_pladser,
      optagede_pladser
    `);

  if (error) {
    throw error;
  }

  return data || [];
}

// Henter den valgte ejendom til detaljesiden.
export async function getPropertyById(ejendom_id) {
  const { data, error } = await supabase
    .from('EJENDOM')
    .select(`
      id,
      navn,
      adresse,
      beskrivelse,
      overskrift,
      salgstekst,
      fordele,
      boligtype,
      antal_boliger,
      areal_m2,
      forventet_faerdig,
      investeringsbeloeb_dkk,
      afkast_min_pct,
      afkast_max_pct,
      samlede_pladser,
      optagede_pladser
    `)
    .eq('id', ejendom_id)
    .maybeSingle();

  if (error) {
    throw error;
  }

  return data;
}

// Navnet på den Storage-bucket, hvor billeder og plantegninger ligger.
const MEDIE_BUCKET = 'ejendomsmedier';

// Laver filsti om til en URL. En fuld URL bruges direkte,
// ellers opfattes filsti som en sti i Supabase Storage.
// Storage-URL'er får filens version på (?v=...), så telefonen henter
// det nye billede, når en fil erstattes, i stedet for en gemt kopi.
async function lavMedieUrl(filsti) {
  if (!filsti) {
    return null;
  }

  if (/^https?:\/\//i.test(filsti)) {
    return filsti;
  }

  const { data } = supabase.storage.from(MEDIE_BUCKET).getPublicUrl(filsti);
  const url = data?.publicUrl;
  if (!url) {
    return null;
  }

  try {
    const svar = await fetch(url.replace('/object/public/', '/object/info/public/'));
    const info = svar.ok ? await svar.json() : null;
    const version = info?.version || info?.last_modified;
    return version ? `${url}?v=${encodeURIComponent(version)}` : url;
  } catch {
    return url;
  }
}

// Henter fotos og plantegninger til den valgte ejendom, sorteret.
export async function getPropertyMedia(ejendom_id) {
  const { data, error } = await supabase
    .from('EJENDOMSMEDIE')
    .select('id, type, fase, filsti, alternativ_tekst, sortering')
    .eq('ejendom_id', ejendom_id)
    .order('sortering', { ascending: true, nullsFirst: false });

  if (error) {
    throw error;
  }

  const medier = await Promise.all(
    (data || []).map(async (medie) => ({
      ...medie,
      url: await lavMedieUrl(medie.filsti),
    }))
  );

  return medier.filter((medie) => medie.url);
}
