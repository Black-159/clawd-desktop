"""Older tests measure the full-size house; this starts their app with house_size = big."""
def tam_boy(cls):
    old = cls.house_defaults
    def house_defaults(self):
        old(self)
        self.options["house_size"] = "big"
    cls.house_defaults = house_defaults
    return cls
