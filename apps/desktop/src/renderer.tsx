import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Welcome } from '@watchforge/ui';
import './styles.css';

const root = document.getElementById('root');
if (!root) throw new Error('Root element not found');

createRoot(root).render(
  <StrictMode>
    <Welcome />
  </StrictMode>,
);
