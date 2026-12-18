import type { StepType } from '../types';
import { SPEED_OPTIONS, STEP_HIGHLIGHT } from '../hooks/useVisualization';
import type { VisualizationState } from '../hooks/useVisualization';

interface VisualizationPlayerProps {
  vizState: VisualizationState;
}

const STEP_TYPE_LABEL: Record<StepType, string> = {
  SELECT_CELL:     '🔵 Select Cell',
  CHECK_CANDIDATE: '🟡 Check Candidate',
  TRY:             '🟡 Try',
  PLACE:           '🟢 Place',
  BACKTRACK:       '🔴 Backtrack',
  DEAD_END:        '🟠 Dead End',
  SOLVED:          '✅ Solved',
};

function StepBadge({ stepType }: { stepType: StepType }) {
  const hl = STEP_HIGHLIGHT[stepType];
  return (
    <span
      style={{ backgroundColor: hl?.hex ?? '#f3f4f6' }}
      className="inline-block px-3 py-1 rounded-full text-xs font-bold text-gray-800"
    >
      {STEP_TYPE_LABEL[stepType] ?? stepType}
    </span>
  );
}

export default function VisualizationPlayer({ vizState }: VisualizationPlayerProps) {
  const {
    currentIndex, totalSteps, playbackState, speed, currentStep,
    play, pause, stepForward, stepBackward, restart, jumpTo, setSpeed,
  } = vizState;

  const isPlaying  = playbackState === 'playing';
  const isFinished = playbackState === 'finished';
  const hasSteps   = totalSteps > 0;

  const explanationBg = currentStep
    ? (STEP_HIGHLIGHT[currentStep.step_type]?.hex ?? '#f9fafb')
    : '#f9fafb';

  return (
    <div className="card space-y-4">

      {/* ── Header: step counter + badge ─────────────────── */}
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="text-xs font-bold uppercase tracking-widest" style={{ color: '#6B7280' }}>
          Visualization
        </span>
        <div className="flex items-center gap-2">
          <span className="text-sm font-bold" style={{ color: '#1A1A2E' }}>
            {hasSteps ? `Step ${currentIndex + 1} / ${totalSteps}` : 'Step 0 / 0'}
          </span>
          {currentStep && <StepBadge stepType={currentStep.step_type} />}
        </div>
      </div>

      {/* ── Progress bar (seekable) ──────────────────────── */}
      {hasSteps && (
        <div className="space-y-1">
          {/* Custom styled range — appearance-none hides the track so we rebuild it */}
          <div style={{ position: 'relative', height: '20px', display: 'flex', alignItems: 'center' }}>
            {/* Track background */}
            <div style={{
              position: 'absolute', left: 0, right: 0, height: '6px',
              borderRadius: '3px', backgroundColor: '#e5e7eb',
            }} />
            {/* Filled portion */}
            <div style={{
              position: 'absolute', left: 0, height: '6px',
              borderRadius: '3px', backgroundColor: '#F5B800',
              width: `${totalSteps > 1 ? (currentIndex / (totalSteps - 1)) * 100 : 0}%`,
              transition: 'width 0.1s',
            }} />
            {/* Actual range input (transparent, sits on top) */}
            <input
              type="range"
              min={0}
              max={totalSteps - 1}
              value={currentIndex}
              onChange={(e) => jumpTo(Number(e.target.value))}
              style={{
                position: 'absolute', left: 0, right: 0, width: '100%',
                height: '6px', opacity: 0, cursor: 'pointer', margin: 0,
                accentColor: '#F5B800',
              }}
            />
            {/* Visible thumb */}
            <div style={{
              position: 'absolute',
              left: `calc(${totalSteps > 1 ? (currentIndex / (totalSteps - 1)) * 100 : 0}% - 8px)`,
              width: '16px', height: '16px', borderRadius: '50%',
              backgroundColor: '#F5B800', border: '2px solid #fff',
              boxShadow: '0 1px 4px rgba(0,0,0,0.2)',
              pointerEvents: 'none',
              transition: 'left 0.1s',
            }} />
          </div>
        </div>
      )}

      {/* ── Explanation panel ────────────────────────────── */}
      <div
        className="rounded-2xl px-4 py-3 text-sm leading-relaxed min-h-[3.5rem]"
        style={{ backgroundColor: explanationBg, color: '#1A1A2E' }}
      >
        {currentStep
          ? currentStep.explanation
          : <span className="italic" style={{ color: '#6B7280' }}>Press Play or Step to start the visualization.</span>
        }
      </div>

      {/* ── Playback controls ────────────────────────────── */}
      <div className="flex flex-wrap items-center gap-2">
        {/* Restart */}
        <button
          onClick={restart}
          disabled={!hasSteps}
          title="Restart"
          className="btn-ghost !px-3 !py-2 text-base"
        >
          ⏮
        </button>

        {/* Step Backward */}
        <button
          onClick={stepBackward}
          disabled={!hasSteps || currentIndex === 0}
          title="Step Back"
          className="btn-ghost !px-3 !py-2 text-base"
        >
          ◀
        </button>

        {/* Play / Pause */}
        <button
          onClick={isPlaying ? pause : play}
          disabled={!hasSteps || isFinished}
          className="px-5 py-2 text-sm font-bold rounded-2xl transition-all disabled:opacity-40 disabled:cursor-not-allowed"
          style={{
            backgroundColor: isPlaying ? '#E8503A' : '#F5B800',
            color: '#1A1A2E',
          }}
        >
          {isPlaying ? '⏸ Pause' : '▶ Play'}
        </button>

        {/* Step Forward */}
        <button
          onClick={stepForward}
          disabled={!hasSteps || isFinished}
          title="Step Forward"
          className="btn-ghost !px-3 !py-2 text-base"
        >
          ▶
        </button>

        {/* Replay */}
        {isFinished && (
          <button
            onClick={() => { restart(); setTimeout(play, 50); }}
            className="px-4 py-2 text-sm font-bold rounded-2xl text-white transition-all"
            style={{ backgroundColor: '#4ECDC4' }}
          >
            ↺ Replay
          </button>
        )}
      </div>

      {/* ── Speed controls ───────────────────────────────── */}
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs font-semibold" style={{ color: '#6B7280' }}>Speed:</span>
        {SPEED_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => setSpeed(opt.value)}
            className="px-3 py-1 rounded-full text-xs font-bold border transition-all"
            style={
              speed === opt.value
                ? { backgroundColor: '#4ECDC4', color: '#fff', borderColor: '#4ECDC4' }
                : { backgroundColor: '#fff', color: '#6B7280', borderColor: '#e5e7eb' }
            }
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* ── Completion banner ────────────────────────────── */}
      {isFinished && (
        <div
          className="rounded-2xl px-4 py-3 text-sm font-semibold"
          style={{ backgroundColor: 'rgba(78,205,196,0.2)', color: '#32B5AC', border: '1px solid rgba(78,205,196,0.4)' }}
        >
          ✅ Visualization complete — {totalSteps} steps executed.
        </div>
      )}
    </div>
  );
}
