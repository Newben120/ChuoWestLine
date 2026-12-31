import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

let draco = null;                       // one decoder for all cars, started with the first

/** @typedef {'missing' | 'network' | 'invalid' | 'aborted'} LoadErrorCode */

export class VehicleLoadError extends Error {
  /** @param {LoadErrorCode} code */
  constructor(code, { carId, url, status, cause } = {}) {
    super(`${carId ?? 'vehicle'}: ${code}${status ? ` (HTTP ${status})` : ''} ${url ?? ''}`.trim(), { cause });
    this.name = 'VehicleLoadError';
    this.code = code;
    this.carId = carId;
    this.url = url;
    this.status = status;
  }
}

async function fetchBytes(url, { carId, signal, onProgress }) {
  let response;
  try {
    response = await fetch(url, { signal });
  } catch (cause) {
    throw new VehicleLoadError(signal?.aborted ? 'aborted' : 'network', { carId, url, cause });
  }
  if (response.status === 404) throw new VehicleLoadError('missing', { carId, url, status: 404 });
  if (!response.ok) throw new VehicleLoadError('network', { carId, url, status: response.status });
  // Content-Length counts compressed bytes when the server compresses, so it is not a usable total then.
  const total = response.headers.get('content-encoding') ? 0 : Number(response.headers.get('content-length')) || 0;
  const chunks = [];
  let loaded = 0;
  try {
    const reader = response.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      chunks.push(value);
      loaded += value.byteLength;
      onProgress?.({ carId, loaded, total });
    }
  } catch (cause) {
    throw new VehicleLoadError(signal?.aborted ? 'aborted' : 'network', { carId, url, cause });
  }
  const bytes = new Uint8Array(loaded);
  let at = 0;
  for (const c of chunks) {
    bytes.set(c, at);
    at += c.byteLength;
  }
  // Development servers answer unknown paths with an HTML page and status 200.
  if (new TextDecoder().decode(bytes.subarray(0, 4)) !== 'glTF') {
    const html = (response.headers.get('content-type') ?? '').includes('text/html');
    throw new VehicleLoadError(html ? 'missing' : 'invalid', { carId, url, status: response.status });
  }
  return bytes.buffer;
}

/** Load one car model and return its glTF result. */
export async function loadCarModel(url, { carId, signal, onProgress, configureLoader } = {}) {
  const buffer = await fetchBytes(url, { carId, signal, onProgress });
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco ??= new DRACOLoader());
  configureLoader?.(loader);
  try {
    return await loader.parseAsync(buffer, url.slice(0, url.lastIndexOf('/') + 1));
  } catch (cause) {
    throw new VehicleLoadError('invalid', { carId, url, cause });
  }
}
