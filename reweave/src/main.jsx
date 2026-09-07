/* ==========================================================================
   main.jsx  —  THE ENTRY POINT
   --------------------------------------------------------------------------
   This is the very first file the browser runs.
   It does only 3 things:
     1. load the global stylesheet
     2. wrap the app in <BrowserRouter> (so URLs / pages work)
        and <AuthProvider> (so every page knows who is logged in)
     3. paint <App /> into <div id="root"> from index.html
   ========================================================================== */

import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'

import App from './App.jsx'
import { AuthProvider } from './context/AuthContext.jsx'
import './styles/global.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
)
