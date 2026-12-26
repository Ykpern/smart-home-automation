"""Replay simulated home events, count device state changes, estimate duty cycles and report conflicting or unknown input events."""
from home_controller import Home

def base_run(data):
    h = Home()
    trace = []
    errors = []
    seconds = {'light': 0, 'heat': 0}
    for i, event in enumerate(data['events']):
        duration = event.get('duration', 1)
        if duration < 0:
            raise ValueError('Invalid duration')
        try:
            state = h.event(event['name'], event['value'])
        except ValueError as exc:
            errors.append({'index': i, 'reason': str(exc)})
            continue
        for k in state:
            seconds[k] += duration * int(state[k])
        trace.append({'index': i, 'duration': duration, **state})
    return {'timeline': trace, 'errors': errors, 'active_seconds': seconds, 'state_changes': sum((sum((v != e['after'][k] for k, v in e['before'].items())) for e in h.log))}


from runtime_audit import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
