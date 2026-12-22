import { createHmac } from 'node:crypto'

/** RFC 6238 time-based one-time password (SHA-1, 30 s, 6 digits), as django-otp computes it. */
export function totp(keyHex: string, now: number = Date.now()): string {
  const counter = Buffer.alloc(8)
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 1000 / 30)))
  const digest = createHmac('sha1', Buffer.from(keyHex, 'hex')).update(counter).digest()
  const offset = digest[digest.length - 1] & 0x0f
  const value = digest.readUInt32BE(offset) & 0x7fffffff
  return String(value % 1_000_000).padStart(6, '0')
}
