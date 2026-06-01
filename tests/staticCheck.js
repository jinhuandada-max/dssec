import { readFile } from 'node:fs/promises';

const requiredFiles = ['index.html', 'styles.css', 'src/app.js', 'src/locationEngine.js', 'manifest.webmanifest'];
for (const file of requiredFiles) {
  const content = await readFile(file, 'utf8');
  if (!content.trim()) {
    throw new Error(`${file} is empty`);
  }
}

const html = await readFile('index.html', 'utf8');
for (const id of ['preset', 'latitude', 'longitude', 'activate', 'mapMarker', 'shareOutput']) {
  if (!html.includes(`id="${id}"`)) {
    throw new Error(`Missing required element #${id}`);
  }
}

const app = await readFile('src/app.js', 'utf8');
if (!app.includes('本 App 仅模拟应用内坐标')) {
  throw new Error('Safety note is missing from application logic');
}

console.log('static checks passed');
