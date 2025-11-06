// API client for Graphcana backend

const API_BASE = import.meta.env.PROD ? '' : '';

// Games
export const getGames = async () => {
  const res = await fetch(`${API_BASE}/games`);
  return res.json();
};

export const loadGame = async (gamename) => {
  const res = await fetch(`${API_BASE}/games/${gamename}`);
  return res.json();
};

export const saveGame = async (data) => {
  const res = await fetch(`${API_BASE}/games`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  return res.json();
};

export const deleteGame = async (gamename) => {
  const res = await fetch(`${API_BASE}/games/${gamename}`, {
    method: 'DELETE'
  });
  return res.json();
};

// Decks
export const getDecks = async () => {
  const res = await fetch(`${API_BASE}/decks`);
  return res.json();
};

export const getDeck = async (filename) => {
  const res = await fetch(`${API_BASE}/decks/${filename}`);
  return res.json();
};

// Graph generation
export const generateGraph = async (lines, seed, decks) => {
  const res = await fetch(`${API_BASE}/generate-graph`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lines, seed, decks })
  });
  return res.json();
};

// Game tree (single game)
export const generateGameTree = async (lines, seed, decks) => {
  const res = await fetch(`${API_BASE}/generate-game-tree`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lines, seed, decks })
  });
  return res.json();
};

// Metagraph (cross-game decision tree)
export const generateMetagraph = async (seed, options = {}) => {
  const res = await fetch(`${API_BASE}/generate-metagraph`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ seed, ...options })
  });
  return res.json();
};
