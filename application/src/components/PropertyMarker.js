import { Marker } from 'react-native-maps';
import { getSeatAvailability } from '../utils/seatAvailability';

export default function PropertyMarker({ property, onPress }) {
  const { label } = getSeatAvailability(property.samlede_pladser, property.optagede_pladser);
  const description = property.adresse ? `${property.adresse} - ${label}` : label;

  return (
    <Marker
      identifier={String(property.id)}
      coordinate={{
        latitude: Number(property.breddegrad),
        longitude: Number(property.laengdegrad),
      }}
      title={property.navn || 'Ejendom'}
      description={description}
      onPress={() => onPress(property.id)}
    />
  );
}