import { Message, UserState } from '../types';

const BASE_URL = '/api';

export interface ChatRequest {
  message: string;
  behavioural_summary: string;
  concerns: string[];
  conversation_history: Message[];
  cbt_context?: string;
}

export interface ChatResponse {
  reply: string;
  updatedSummary: string;
  suggestedTags: string[];
}

let authToken: string | null = localStorage.getItem('lifebuddy_auth_token');

export const apiService = {
  setToken(token: string) {
    authToken = token;
    localStorage.setItem('lifebuddy_auth_token', token);
  },

  clearToken() {
    authToken = null;
    localStorage.removeItem('lifebuddy_auth_token');
  },

  getToken() {
    return authToken;
  },

  getHeaders() {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    if (authToken) {
      headers['Authorization'] = `Bearer ${authToken}`;
    }
    return headers;
  },

  async ping() {
    try {
      const response = await fetch(`${BASE_URL}/ping`);
      return response.ok;
    } catch (error) {
      console.error('Ping failed:', error);
      return false;
    }
  },

  async register(username: string, password: string, name?: string): Promise<{ token: string; user: UserState }> {
    const response = await fetch(`${BASE_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password, name }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Registration failed');
    }

    const data = await response.json();
    this.setToken(data.token);
    return data;
  },

  async login(username: string, password: string): Promise<{ token: string; user: UserState }> {
    const response = await fetch(`${BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Login failed');
    }

    const data = await response.json();
    this.setToken(data.token);
    return data;
  },

  async getUserState(): Promise<UserState> {
    const response = await fetch(`${BASE_URL}/user/state`, {
      headers: this.getHeaders(),
    });

    if (!response.ok) {
      throw new Error('Failed to fetch user state');
    }

    return response.json();
  },

  async updateProfile(name: string, bio: string): Promise<UserState> {
    const response = await fetch(`${BASE_URL}/user/profile`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ name, bio }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Failed to update profile');
    }

    return response.json();
  },

  async saveQuizResult(date: string, type: 'daily' | 'weekly', score: number, maxScore: number, label?: string): Promise<UserState> {
    const response = await fetch(`${BASE_URL}/user/quiz`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ date, type, score, maxScore, label }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Failed to save quiz result');
    }

    return response.json();
  },

  async saveOnboarding(concerns: string[]): Promise<UserState> {
    const response = await fetch(`${BASE_URL}/user/onboarding`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify({ concerns }),
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.detail || 'Failed to save onboarding');
    }

    return response.json();
  },

  async query(data: ChatRequest): Promise<ChatResponse> {
    const response = await fetch(`${BASE_URL}/query`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      let errorMessage = response.statusText;
      try {
        const errorData = await response.json();
        errorMessage = typeof errorData.detail === 'object' 
          ? JSON.stringify(errorData.detail) 
          : (errorData.detail || errorData.error || JSON.stringify(errorData));
      } catch {
        try {
          errorMessage = await response.text() || response.statusText;
        } catch {
          // Fallback
        }
      }
      throw new Error(`Chat request failed: ${errorMessage}`);
    }

    return response.json();
  }
};
