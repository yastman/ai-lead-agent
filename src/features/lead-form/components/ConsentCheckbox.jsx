import { PRIVACY_POLICY_URL } from '../constants'

export const ConsentCheckbox = ({ checked, colors, onToggle }) => (
  <div className="flex items-start space-x-3 mb-6 pl-1">
    <div
      className="flex-shrink-0 w-[18px] h-[18px] mt-[2px] border cursor-pointer flex items-center justify-center transition-colors rounded-[2px]"
      style={{
        borderColor: checked ? colors.gold : '#6b7280',
        backgroundColor: checked ? colors.gold : 'transparent',
      }}
      onClick={onToggle}
    >
      {checked && (
        <svg width="8" height="6" viewBox="0 0 10 8" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path
            d="M1 4L3.5 6.5L9 1"
            stroke={colors.modalBg}
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      )}
    </div>

    <div className="flex-1 text-[11px] text-gray-300 font-light leading-[1.35] ml-1">
      Натискаючи кнопку надіслати, Ви погоджуєтесь на обробку <br />
      особистих даних та погоджуєтесь з{' '}
      <a
        href={PRIVACY_POLICY_URL}
        target="_blank"
        rel="noopener noreferrer"
        className="underline hover:text-white transition-colors"
        style={{
          color: colors.gold,
          textDecorationColor: 'rgba(212, 180, 101, 0.5)',
        }}
      >
        Політикою конфіденційності
      </a>
      .
    </div>
  </div>
)
