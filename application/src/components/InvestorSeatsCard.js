import { View, Text, StyleSheet } from 'react-native';

import { SERIF, FARVER, kortStil, labelStil, stregStil } from '../theme';

// Vælger tekst og farver til statusmærket ud fra antal ledige pladser.
function hentStatus(ledige) {
  if (ledige <= 0) {
    return { tekst: 'Fuldtegnet', kant: FARVER.maerkeKant, farve: FARVER.tekstDaempet };
  }
  if (ledige <= 2) {
    return { tekst: 'Få pladser tilbage', kant: '#E9C98F', farve: '#8A5A12' };
  }
  return { tekst: 'Åben for investorer', kant: '#BFD8C7', farve: FARVER.groen };
}

// Beregner prisen pr. plads, hvis beløbet deles ligeligt, afrundet til hele tusinder.
// Giver null, hvis tallene mangler.
function beregnPrisPrPlads(beloeb, pladser) {
  if (beloeb == null || !pladser) {
    return null;
  }
  return Math.round(Number(beloeb) / pladser / 1000) * 1000;
}

// Tegner én plads som en lille person: grøn hvis ledig, grå hvis optaget.
function Plads({ optaget }) {
  const farve = optaget ? FARVER.graa : FARVER.groen;
  return (
    <View style={[styles.plads, { backgroundColor: optaget ? FARVER.graaLys : FARVER.groenLys }]}>
      <View style={[styles.hoved, { backgroundColor: farve }]} />
      <View style={[styles.krop, { backgroundColor: farve }]} />
    </View>
  );
}

// Viser investorpladserne som et kort: status, antal ledige, én ikon pr. plads og pris pr. plads.
export default function InvestorSeatsCard({ samlede, optagede, investeringsbeloeb }) {
  const total = Math.max(0, samlede ?? 0);
  const optaget = Math.min(Math.max(0, optagede ?? 0), total);
  const ledige = total - optaget;
  const status = hentStatus(ledige);
  const prisPrPlads = beregnPrisPrPlads(investeringsbeloeb, total);

  return (
    <View style={kortStil}>
      <View style={styles.top}>
        <Text style={styles.titel}>Investorpladser</Text>
        <Text style={[styles.maerke, { borderColor: status.kant, color: status.farve }]}>
          {status.tekst}
        </Text>
      </View>

      <View style={stregStil} />

      <Text style={styles.hovedtal}>{ledige}</Text>
      <Text style={styles.hovedtalTekst}>
        af {total} pladser er {ledige === 1 ? 'ledig' : 'ledige'}
      </Text>

      <View
        style={styles.pladser}
        accessible
        accessibilityLabel={`${optaget} af ${total} pladser er optaget, ${ledige} er ledige`}
      >
        {Array.from({ length: total }, (_, i) => (
          <Plads key={i} optaget={i < optaget} />
        ))}
      </View>

      <View style={styles.forklaring}>
        <View style={[styles.prik, { backgroundColor: FARVER.groen }]} />
        <Text style={styles.forklaringTekst}>Ledig</Text>
        <View style={[styles.prik, { backgroundColor: FARVER.graa, marginLeft: 14 }]} />
        <Text style={styles.forklaringTekst}>Optaget</Text>
      </View>

      {prisPrPlads != null && (
        <>
          <View style={stregStil} />
          <Text style={labelStil}>Pris pr. plads</Text>
          <Text style={styles.vaerdi}>ca. {prisPrPlads.toLocaleString('da-DK')} kr.</Text>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  top: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  titel: { fontFamily: SERIF, fontSize: 24, color: FARVER.tekst, flexShrink: 1, paddingRight: 12 },
  maerke: {
    fontSize: 12,
    fontWeight: '600',
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 4,
    overflow: 'hidden',
  },
  hovedtal: { fontFamily: SERIF, fontSize: 56, lineHeight: 62, color: FARVER.hovedtal },
  hovedtalTekst: { fontSize: 15, color: FARVER.tekstMellem, marginTop: 2 },
  pladser: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 14 },
  plads: {
    width: 36,
    height: 36,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  hoved: { width: 9, height: 9, borderRadius: 5, marginBottom: 2 },
  krop: { width: 16, height: 8, borderTopLeftRadius: 8, borderTopRightRadius: 8 },
  forklaring: { flexDirection: 'row', alignItems: 'center', marginTop: 10 },
  prik: { width: 8, height: 8, borderRadius: 4, marginRight: 5 },
  forklaringTekst: { fontSize: 12, color: FARVER.tekstDaempet },
  vaerdi: { fontSize: 18, fontWeight: '700', color: FARVER.tekst, marginTop: 8 },
});
