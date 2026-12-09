/**
 * apiConfig.ts
 * Centralized API configuration for AgroVision / Farmer AI Chatbot.
 *
 * Priority: VITE_API_BASE_URL → VITE_FASTAPI_URL → Render production URL
 * For local development, set VITE_FASTAPI_URL=http://localhost:8000 in .env
 */

const isLocalhost = typeof window !== 'undefined' && (
  window.location.hostname === 'localhost' ||
  window.location.hostname === '127.0.0.1' ||
  window.location.hostname.startsWith('192.168.') ||
  window.location.hostname.startsWith('10.')
);

const envUrl = (import.meta.env.VITE_API_BASE_URL || import.meta.env.VITE_FASTAPI_URL || '').trim();

function resolveBaseUrl(): string {
  if (envUrl) {
    // If running in local browser and configured URL points to dead onrender instance, fallback to localhost:8000
    if (isLocalhost && envUrl.includes('onrender.com')) {
      return 'http://localhost:8000';
    }
    // Never use a localhost or loopback envUrl when hosted on a public domain (e.g. GitHub Pages)
    if (!isLocalhost && (envUrl.includes('localhost') || envUrl.includes('127.0.0.1'))) {
      return 'https://agrovision-ai-backend.onrender.com';
    }
    return envUrl;
  }
  return isLocalhost ? 'http://localhost:8000' : 'https://agrovision-ai-backend.onrender.com';
}

export const API_BASE_URL = resolveBaseUrl().replace(/\/$/, '');

export const PREDICT_ENDPOINT      = `${API_BASE_URL}/api/v1/predict`;
export const HEALTH_ENDPOINT       = `${API_BASE_URL}/api/v1/health`;
export const CHAT_ENDPOINT         = `${API_BASE_URL}/api/chat`;
export const CROP_DISEASE_ENDPOINT = `${API_BASE_URL}/api/crop-disease`;

export const isProduction = !API_BASE_URL.includes('localhost') && !API_BASE_URL.includes('127.0.0.1');


