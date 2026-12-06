export default function Stamp({ pass, score }: { pass: boolean; score?: number }) {
  return (
    <span className={pass ? 'stamp stamp-pass' : 'stamp stamp-hold'}>
      {pass ? 'Eligible' : 'Hold'}
      {score !== undefined ? <span className="stamp-number">{score}</span> : null}
    </span>
  )
}
