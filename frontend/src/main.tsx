import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
// The map library's own styles come first, so the app's rules for the map win on a tie.
import 'maplibre-gl/dist/maplibre-gl.css';
import './styles.css';

const root = document.getElementById('root');
if (!root) throw new Error('Missing #root element');

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
