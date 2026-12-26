from home_controller import Home
h = Home()
assert h.event('motion', 1)['light']
assert h.event('temperature', 18)['heat']
assert h.event('temperature', 22)['heat'] is False
print('Automation tests passed')
