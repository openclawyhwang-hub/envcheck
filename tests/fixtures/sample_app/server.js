// Sample Node module — tests process.env parsing.
const db = process.env.DATABASE_URL;
const port = process.env["PORT"] || 3000;
const cacheUrl = process.env.REDIS_URL;       // UNDECLARED
const log = process.env.LOG_LEVEL;
