export const FormStatus = ({ submissionStatus, draftStatus, debugInfo }) => {
  if (!submissionStatus && !draftStatus && !debugInfo) return null

  return (
    <div className="mt-4 space-y-2">
      {submissionStatus && (
        <p
          className={`text-sm ${
            submissionStatus.type === 'success' ? 'text-green-400' : 'text-red-400'
          }`}
        >
          {submissionStatus.message}
        </p>
      )}
      {draftStatus && <p className="text-xs text-gray-400">{draftStatus}</p>}
      {debugInfo && import.meta.env.DEV && (
        <pre className="text-xs text-gray-400 bg-black/40 rounded p-2 whitespace-pre-wrap break-all">
          {debugInfo}
        </pre>
      )}
    </div>
  )
}
