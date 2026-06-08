/**
 * Single-line text input used across the lead form.
 * Extracted to remove the repeated input markup (DRY) and keep the error
 * styling/rendering consistent for every field.
 *
 * Accessibility: every field gets a programmatic <label> (visually hidden via
 * sr-only) tied to the input by id, plus aria-invalid/aria-describedby when an
 * error is shown — screen readers and autofill rely on this.
 */
export const TextField = ({
  type = 'text',
  name,
  value,
  placeholder,
  label,
  error,
  colors,
  onChange,
}) => {
  const errorId = `${name}-error`
  return (
    <div className="relative">
      <label htmlFor={name} className="sr-only">
        {label || placeholder}
      </label>
      <input
        id={name}
        type={type}
        name={name}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={error ? errorId : undefined}
        className="w-full bg-transparent border-b text-white placeholder-gray-400 py-2.5 focus:outline-none focus:border-white transition-colors text-[15px] font-light"
        style={{ borderColor: error ? colors.error : colors.inputBorder }}
      />
      {error && (
        <p
          id={errorId}
          className="absolute top-full mt-1 left-0 text-[11px] font-normal tracking-wide"
          style={{ color: colors.error }}
        >
          {error}
        </p>
      )}
    </div>
  )
}
