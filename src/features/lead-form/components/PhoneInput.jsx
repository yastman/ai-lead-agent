import ReactPhoneInput from 'react-phone-input-2'
import 'react-phone-input-2/lib/style.css'

export const PhoneInput = ({ value, error, colors, onChange }) => {
  const handleChange = (phone) => {
    onChange({ target: { name: 'phone', value: phone } })
  }

  return (
    <div className="relative">
      <style>{`
        .phone-input .react-tel-input .form-control {
          background: transparent !important;
          border: none !important;
          border-bottom: 1px solid ${error ? colors.error : colors.inputBorder} !important;
          border-radius: 0 !important;
          color: white !important;
          font-size: 15px !important;
          font-weight: 300 !important;
          width: 100% !important;
          height: auto !important;
          padding: 10px 10px 10px 52px !important;
          font-family: 'Montserrat', sans-serif !important;
        }
        .phone-input .react-tel-input .form-control::placeholder {
          color: #9ca3af !important;
        }
        .phone-input .react-tel-input .form-control:focus {
          border-bottom-color: white !important;
          outline: none !important;
          box-shadow: none !important;
        }
        .phone-input .react-tel-input .flag-dropdown {
          background: transparent !important;
          border: none !important;
          border-bottom: 1px solid ${error ? colors.error : colors.inputBorder} !important;
          border-radius: 0 !important;
        }
        .phone-input .react-tel-input .flag-dropdown:hover,
        .phone-input .react-tel-input .flag-dropdown.open {
          background: transparent !important;
        }
        .phone-input .react-tel-input .selected-flag {
          background: transparent !important;
          padding: 0 8px !important;
        }
        .phone-input .react-tel-input .selected-flag:hover,
        .phone-input .react-tel-input .selected-flag:focus {
          background: transparent !important;
        }
        .phone-input .react-tel-input .country-list {
          background: #1e293b !important;
          color: white !important;
          border: 1px solid #2a3446 !important;
        }
        .phone-input .react-tel-input .country-list .country:hover,
        .phone-input .react-tel-input .country-list .country.highlight {
          background: #2a3446 !important;
        }
        .phone-input .react-tel-input .country-list .country-name {
          color: white !important;
        }
        .phone-input .react-tel-input .country-list .dial-code {
          color: #9ca3af !important;
        }
        .phone-input .react-tel-input .country-list .search-box {
          background: #151e2f !important;
          border: 1px solid #2a3446 !important;
          color: white !important;
        }
      `}</style>
      <div className="phone-input">
        <ReactPhoneInput
          country="ua"
          value={value}
          onChange={handleChange}
          preferredCountries={['ua']}
          enableSearch
          searchPlaceholder="Пошук..."
          inputProps={{ name: 'phone', 'aria-label': 'Номер телефону' }}
        />
      </div>
      {error && (
        <p
          className="absolute top-full mt-1 left-0 text-[11px] font-normal tracking-wide"
          style={{ color: colors.error }}
        >
          {error}
        </p>
      )}
    </div>
  )
}
