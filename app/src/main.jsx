import './app.css'; // first: it sets the order of the style layers every screen's sheet uses
import { createRoot } from 'react-dom/client';
import App from './App.jsx';

createRoot(document.getElementById('root')).render(<App />);
