import { Platform } from 'react-native';

// Telefonens indbyggede serif-skrift: Georgia på iPhone, standard-serif på Android.
export const SERIF = Platform.select({ ios: 'Georgia', android: 'serif', default: 'serif' });

// Fælles farver til kortene på detaljesiden (creme "faktaark"-stil).
export const FARVER = {
  kortBaggrund: '#FAF4EC',
  kortKant: '#E8DFD2',
  tekst: '#1F1D1A',
  tekstDaempet: '#6B655C',
  tekstMellem: '#4A4640',
  hovedtal: '#8C7B63',
  maerkeTekst: '#6B5A3E',
  maerkeKant: '#E0D5C3',
  groen: '#3B7A57',
  groenLys: '#E3EFE6',
  graa: '#B4ADA2',
  graaLys: '#EFE8DD',
};

// Fælles opsætning af et kort: creme baggrund, tynd kant og runde hjørner.
export const kortStil = {
  marginTop: 20,
  padding: 20,
  borderRadius: 12,
  borderWidth: 1,
  borderColor: FARVER.kortKant,
  backgroundColor: FARVER.kortBaggrund,
};

// Lille overskrift med store bogstaver og luft mellem bogstaverne.
export const labelStil = {
  fontSize: 11,
  letterSpacing: 1.3,
  color: FARVER.tekstDaempet,
  textTransform: 'uppercase',
};

// Tynd vandret streg, der deler kortet op.
export const stregStil = {
  height: 1,
  backgroundColor: FARVER.kortKant,
  marginVertical: 16,
};
