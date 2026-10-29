"""frother — a lean generative-agent testbed for design fixation.

Jobs (each independently runnable and resumable):
  calib   adoptability pilot -> selects the seeded attribute
  study1  individual fixation replication (brief x exposure)
  B       transmission chains (serial reproduction)
  C       nominal vs interacting teams (collaborative fixation)
  E       assimilation vs contrast (copy or differentiate, by facet)
  D       team pilot with instruction as a factor (SIS / R0 gate)
  D2      convergence vs contagion: revise alone / see 3 / see 7, no seed
  profile attractive-feature protocol for one model (prior, drift, social, scan)

Every job appends one CSV row per completed unit as it goes, and skips units
already recorded, so a job can be stopped and restarted at any time.
"""
__version__ = "0.5.3"
