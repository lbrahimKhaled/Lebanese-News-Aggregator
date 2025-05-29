

import axios from 'axios';

const DOMAIN = import.meta.env.VITE_API_URL;

export interface UserPreferences {
  source_ids: string[];
  language: string | null;
  
}

export async function fetchPreferences(): Promise<UserPreferences | null> {
  try {
    const token = localStorage.getItem('authToken');
    if (!token) {
      console.warn('No auth token found, skipping preferences fetch');
      return null;
    }

    const res = await axios.get(`${DOMAIN}/api/users/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });

   
    const prefs = res.data?.preferences || {};
    return {
      source_ids: prefs.source_ids || [],
      language: prefs.language || null,
    };
  } catch (error) {
    console.error('Error fetching preferences:', error);
    return null;
  }
}
