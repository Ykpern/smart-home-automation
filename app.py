class Home:

    def __init__(self):
        self.devices = {'light': False, 'heat': False}
        self.log = []

    def event(self, name, value):
        before = self.devices.copy()
        if name == 'motion':
            self.devices['light'] = bool(value)
        elif name == 'temperature':
            self.devices['heat'] = float(value) < 19
        else:
            raise ValueError('Unknown event')
        self.log.append({'event': name, 'before': before, 'after': self.devices.copy()})
        return self.devices.copy()
if __name__ == '__main__':
    h = Home()
    print(h.event('motion', True))
    print(h.event('temperature', 17))
