import { useEffect, useState } from 'react';
import {
  ScrollView,
  View,
  Text,
  Image,
  ActivityIndicator,
  StyleSheet,
  useWindowDimensions,
} from 'react-native';

import PhotoGallery from '../components/PhotoGallery';
import InvestorSeatsCard from '../components/InvestorSeatsCard';
import KeyFiguresCard from '../components/KeyFiguresCard';
import PropertyIntro from '../components/PropertyIntro';
import WhyInvestList from '../components/WhyInvestList';
import ProcessSteps from '../components/ProcessSteps';
import InterestBar from '../components/InterestBar';
import { FARVER, labelStil } from '../theme';
import { getPropertyById, getPropertyMedia } from '../services/properties';

// Detaljesiden: henter den valgte ejendom og dens billeder og viser alle oplysninger.
export default function PropertyDetailsScreen({ route, navigation }) {
  const { ejendom_id } = route.params;
  const { width } = useWindowDimensions();

  const [property, setProperty] = useState(null);
  const [media, setMedia] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;

    // Henter ejendom og medier samtidig og gemmer dem i state.
    async function loadProperty() {
      setLoading(true);
      setError(null);
      setProperty(null);
      setMedia([]);

      try {
        // Billeder må ikke vælte siden: fejler de, vises ejendommen uden.
        const [data, mediaData] = await Promise.all([
          getPropertyById(ejendom_id),
          getPropertyMedia(ejendom_id).catch(() => []),
        ]);

        if (active) {
          setProperty(data);
          setMedia(mediaData);
        }
      } catch (err) {
        if (active) {
          setError('Ejendommen kunne ikke hentes. Prøv igen senere.');
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadProperty();

    return () => {
      active = false;
    };
  }, [ejendom_id]);

  if (loading) {
    return <ActivityIndicator size="large" style={styles.center} />;
  }

  if (error) {
    return <Text style={styles.message}>{error}</Text>;
  }

  if (!property) {
    return <Text style={styles.message}>Ejendommen blev ikke fundet.</Text>;
  }

  const fotos = media.filter((m) => m.type === 'foto');
  const plantegninger = media.filter((m) => m.type === 'plantegning');
  const billedBredde = width - 40;

  return (
    <View style={styles.side}>
      <ScrollView contentContainerStyle={styles.container}>
        <PhotoGallery
          photos={fotos}
          width={billedBredde}
          fallbackLabel={property.navn}
        />

        <PropertyIntro property={property} />

        <WhyInvestList fordele={property.fordele} />

        <KeyFiguresCard
          investeringsbeloeb={property.investeringsbeloeb_dkk}
          afkastMin={property.afkast_min_pct}
          afkastMax={property.afkast_max_pct}
          samledePladser={property.samlede_pladser}
        />

        <ProcessSteps />

        <InvestorSeatsCard
          samlede={property.samlede_pladser}
          optagede={property.optagede_pladser}
          investeringsbeloeb={property.investeringsbeloeb_dkk}
        />

        {plantegninger.length > 0 && (
          <>
            <Text style={[labelStil, styles.sektion]}>
              {plantegninger.length === 1 ? 'Plantegning' : 'Plantegninger'}
            </Text>
            {plantegninger.map((plan) => (
              <FloorPlanImage key={plan.id} plan={plan} width={billedBredde} />
            ))}
          </>
        )}

        {property.beskrivelse ? (
          <Text style={styles.forbehold}>ⓘ {property.beskrivelse}</Text>
        ) : null}
      </ScrollView>

      <InterestBar
        property={property}
        onPress={() =>
          navigation.navigate('Contact', {
            ejendom_id: property.id,
          })
        }
      />
    </View>
  );
}

// Viser plantegningen i dens eget format, så der ikke kommer tom kant rundt om.
function FloorPlanImage({ plan, width }) {
  const [ratio, setRatio] = useState(4 / 3);

  useEffect(() => {
    let active = true;
    Image.getSize(
      plan.url,
      (w, h) => {
        if (active && w > 0 && h > 0) {
          setRatio(w / h);
        }
      },
      () => {}
    );
    return () => {
      active = false;
    };
  }, [plan.url]);

  return (
    <Image
      source={{ uri: plan.url }}
      style={[styles.floorplan, { width, height: width / ratio }]}
      resizeMode="contain"
      accessibilityLabel={plan.alternativ_tekst || 'Plantegning'}
    />
  );
}

const styles = StyleSheet.create({
  side: { flex: 1, backgroundColor: '#fff' },
  container: { padding: 20, paddingBottom: 32 },
  center: { flex: 1 },
  message: { padding: 20 },
  sektion: { marginTop: 24 },
  floorplan: { marginTop: 8, backgroundColor: '#fff' },
  forbehold: { fontSize: 12, lineHeight: 18, color: FARVER.tekstDaempet, marginTop: 24 },
});
