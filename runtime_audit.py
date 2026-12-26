"""Device state durations and simulated energy estimate."""

def analyze(data):
    state={"light":False,"heater":False}
    duration={name:0 for name in state}
    transitions=[]
    for index,event in enumerate(data["events"]):
        name,value=event["name"],event["value"]
        before=dict(state)
        if name=="motion": state["light"]=bool(value)
        if name=="temperature":
            if value<18: state["heater"]=True
            elif value>22: state["heater"]=False
        seconds=event["duration"]
        if seconds<0: raise ValueError("Negative duration")
        for device,on in state.items():
            if on: duration[device]+=seconds
            if before[device]!=on: transitions.append({"event":index,"device":device,"active":on})
    watts={"light":12,"heater":1000}
    energy={name:round(watts[name]*seconds/3600000,8) for name,seconds in duration.items()}
    return {"runtime_seconds":duration,"transitions":transitions,"estimated_energy_kwh":energy}
