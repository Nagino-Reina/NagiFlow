const UNITS = ['B', 'KB', 'MB', 'GB', 'TB']

/** A number of bytes in the largest unit that keeps it at 1 or more. */
export function fileSize(bytes: number, format: (value: number) => string = String): string {
  let value = bytes
  let unit = 0
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024
    unit += 1
  }
  const rounded = unit === 0 || value >= 100 ? Math.round(value) : Math.round(value * 10) / 10
  return `${format(rounded)} ${UNITS[unit]}`
}
