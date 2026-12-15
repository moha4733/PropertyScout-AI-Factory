import { View, Text, StyleSheet } from 'react-native';

import { SERIF, FARVER } from '../theme';

// Samler de faktaoplysninger, der findes, til korte mærker, fx "6 boliger".
function lavFakta({ boligtype, antal_boliger, areal_m2, forventet_faerdig }) {
  const fakta = [];
  if (boligtype) fakta.push(boligtype);
  if (antal_boliger) fakta.push(`${antal_boliger} ${antal_boliger === 1 ? 'bolig' : 'boliger'}`);
  if (areal_m2) fakta.push(`Ca. ${areal_m2} m² pr. bolig`);
  if (forventet_faerdig) fakta.push(`Klar ${forventet_faerdig}`);
  return fakta;
}

// Toppen af detaljesiden: adresse, salgsoverskrift, kort tekst og faktamærker.
export default function PropertyIntro({ property }) {
  const fakta = lavFakta(property);

  return (
    <View>
      {property.adresse ? (
        <Text style={styles.adresse}>📍 {property.adresse}</Text>
      ) : null}

      <Text style={styles.overskrift}>{property.overskrift || property.navn}</Text>

      {property.salgstekst ? (
        <Text style={styles.salgstekst}>
          {property.overskrift ? `${property.navn}: ` : ''}
          {property.salgstekst}
        </Text>
      ) : null}

      {fakta.length > 0 && (
        <View style={styles.fakta}>
          {fakta.map((tekst) => (
            <Text key={tekst} style={styles.faktaMaerke}>
              {tekst}
            </Text>
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  adresse: { fontSize: 13, color: FARVER.tekstDaempet },
  overskrift: {
    fontFamily: SERIF,
    fontSize: 28,
    lineHeight: 34,
    color: FARVER.tekst,
    marginTop: 6,
  },
  salgstekst: { fontSize: 15, lineHeight: 22, color: FARVER.tekstMellem, marginTop: 8 },
  fakta: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 14 },
  faktaMaerke: {
    fontSize: 12,
    color: FARVER.tekstMellem,
    backgroundColor: FARVER.kortBaggrund,
    borderWidth: 1,
    borderColor: FARVER.kortKant,
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 4,
    overflow: 'hidden',
  },
});
