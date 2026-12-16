// B4: passkeys in the browser. The server sends WebAuthn options as JSON (base64url for binary);
// these helpers turn them into what navigator.credentials expects and the answer back into JSON.

type Json = Record<string, unknown>;

export function fromB64u(s: string): ArrayBuffer {
  const b64 = s.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - (s.length % 4)) % 4);
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out.buffer;
}

export function toB64u(buf: ArrayBuffer | ArrayBufferView): string {
  const bytes = buf instanceof ArrayBuffer ? new Uint8Array(buf) : new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength);
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function passkeysSupported(): boolean {
  return typeof window !== "undefined" && typeof window.PublicKeyCredential === "function" && !!navigator.credentials;
}

type Desc = { id: string; type: string; transports?: string[] };
const descs = (list: unknown) =>
  Array.isArray(list) ? (list as Desc[]).map((d) => ({ ...d, id: fromB64u(d.id), type: "public-key" as const })) : undefined;

export function creationOptions(o: Json): PublicKeyCredentialCreationOptions {
  const user = o.user as { id: string; name: string; displayName: string };
  return {
    ...(o as unknown as PublicKeyCredentialCreationOptions),
    challenge: fromB64u(o.challenge as string),
    user: { ...user, id: fromB64u(user.id) },
    excludeCredentials: descs(o.excludeCredentials) as PublicKeyCredentialDescriptor[] | undefined,
  };
}

export function requestOptions(o: Json): PublicKeyCredentialRequestOptions {
  return {
    ...(o as unknown as PublicKeyCredentialRequestOptions),
    challenge: fromB64u(o.challenge as string),
    allowCredentials: descs(o.allowCredentials) as PublicKeyCredentialDescriptor[] | undefined,
  };
}

function credentialJson(c: PublicKeyCredential): Json {
  const r = c.response as AuthenticatorAttestationResponse & AuthenticatorAssertionResponse;
  const response: Json = { clientDataJSON: toB64u(r.clientDataJSON) };
  if ("attestationObject" in r && r.attestationObject) {
    response.attestationObject = toB64u(r.attestationObject);
    response.transports = typeof r.getTransports === "function" ? r.getTransports() : [];
  } else {
    response.authenticatorData = toB64u(r.authenticatorData);
    response.signature = toB64u(r.signature);
    if (r.userHandle) response.userHandle = toB64u(r.userHandle);
  }
  return { id: c.id, rawId: toB64u(c.rawId), type: c.type, response, clientExtensionResults: {} };
}

/** Make a passkey on this device. Rejects if the person cancels. */
export async function createPasskey(options: Json): Promise<Json> {
  const c = (await navigator.credentials.create({ publicKey: creationOptions(options) })) as PublicKeyCredential | null;
  if (!c) throw new Error("cancelled");
  return credentialJson(c);
}

/** Sign with a passkey on this device. Rejects if the person cancels. */
export async function signWithPasskey(options: Json): Promise<Json> {
  const c = (await navigator.credentials.get({ publicKey: requestOptions(options) })) as PublicKeyCredential | null;
  if (!c) throw new Error("cancelled");
  return credentialJson(c);
}
