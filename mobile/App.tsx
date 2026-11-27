import React from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { QuestionnaireProvider } from './src/context/QuestionnaireContext';
import { SpeechProvider } from './src/context/SpeechContext';
import { RootStackParamList } from './src/types/navigation';
import LanguageScreen from './src/screens/LanguageScreen';
import QuestionScreen from './src/screens/QuestionScreen';
import PhoneScreen from './src/screens/PhoneScreen';
import ResultsScreen from './src/screens/ResultsScreen';

const Stack = createNativeStackNavigator<RootStackParamList>();

export default function App() {
  return (
    <SpeechProvider>
      <QuestionnaireProvider>
        <NavigationContainer>
          <Stack.Navigator screenOptions={{ headerShown: false, animation: 'slide_from_right' }}>
            <Stack.Screen name="Language" component={LanguageScreen} />
            <Stack.Screen name="Question" component={QuestionScreen} />
            <Stack.Screen name="Phone" component={PhoneScreen} />
            <Stack.Screen name="Results" component={ResultsScreen} />
          </Stack.Navigator>
        </NavigationContainer>
      </QuestionnaireProvider>
    </SpeechProvider>
  );
}
