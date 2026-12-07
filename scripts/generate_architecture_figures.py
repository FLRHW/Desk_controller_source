#!/usr/bin/env python3
"""Regenerate documentation illustrations; requires matplotlib, not used by firmware."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / 'docs/images'
out.mkdir(exist_ok=True)
plt.rcParams.update({'font.size': 11, 'svg.fonttype': 'none', 'axes.spines.top': False,
                     'axes.spines.right': False, 'figure.facecolor': 'white', 'axes.facecolor': 'white'})
# Illustrative motor model: travel rate proportional to applied duty. Firmware
# controls PWM; it does not promise this speed/position relationship on hardware.
dt, t, height = .002, 0., 20.
times, heights, duties = [0.], [20.], [0.]
while height < 50:
    ramp = min(50., 50. * t / 1.)
    approach = 50. if height <= 45 else 20. + (50. - height) * 30. / 5.
    duty = min(ramp, approach)
    height = min(50., height + 5. * duty / 50. * dt)
    t += dt
    times.append(t); heights.append(height); duties.append(duty)
end = t
times += [end, end + .35]; heights += [50., 50.]; duties += [0., 0.]
decel_start = next(x for x, h in zip(times, heights) if h >= 45)
fig, axes = plt.subplots(2, 1, figsize=(10, 5.6), sharex=True, layout='constrained')
fig.suptitle('Example commanded PWM profile: 20 cm → 50 cm', fontsize=15, weight='bold')
for ax in axes:
    ax.axvspan(0, 1, color='#dbeafe', label='Ramp up')
    ax.axvspan(decel_start, end, color='#fef3c7', label='Deceleration')
    ax.grid(alpha=.2)
axes[0].plot(times, duties, color='#047857', linewidth=2.4)
axes[0].set(ylabel='PWM duty (%)', ylim=(-2, 58))
axes[0].annotate('Cruise: 50%', (3, 50), xytext=(3, 54), ha='center')
axes[0].annotate('Approach floor: 20%\nthen OFF at target', (end-.01, 20),
                 xytext=(end-1.5, 31), arrowprops={'arrowstyle': '->'}, ha='center')
axes[0].legend(loc='lower center', ncol=2, frameon=False)
axes[1].plot(times, heights, color='#1d4ed8', linewidth=2.3)
axes[1].axhline(45, color='#a16207', linestyle='--', linewidth=1)
axes[1].text(1.25, 45.7, 'Deceleration starts at 45 cm (target − 5 cm)', fontsize=10)
axes[1].set(xlabel='Illustrative elapsed time (s)', ylabel='Illustrative height (cm)', ylim=(18, 53))
fig.text(.5, -.025, 'Ramp: 1 s. Height trace assumes speed proportional to PWM; it is not measured hardware performance.', ha='center', fontsize=9)
fig.savefig(out / 'motion_profile.svg', bbox_inches='tight'); plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 3.6), layout='constrained')
ax.step([0, .05, .25, .6], [4, 2, 1.2, 1.2], where='post', color='#b45309', linewidth=2.6)
ax.axvline(.05, color='#64748b', linestyle='--', linewidth=1)
ax.axvline(.25, color='#64748b', linestyle='--', linewidth=1)
ax.text(.012, 4.2, 'Point 1\n4.0 A', ha='left')
ax.text(.15, 2.2, 'Point 2: 2.0 A', ha='center')
ax.text(.43, 1.4, 'Point 3: 1.2 A\nsteady ceiling', ha='center')
ax.set(title='Example current envelope: constant ceilings, not interpolation', xlabel='Time from excitation start (ms)', ylabel='Current limit (A)', ylim=(0, 5), xlim=(0, .6))
ax.set_xticks([0, .05, .25, .6], ['0', '50 (T1)', '250 (T2)', '600'])
ax.grid(alpha=.2)
fig.savefig(out / 'current_envelope.svg', bbox_inches='tight');plt.close(fig)
for image in out.glob('*.svg'):
    image.write_text('\n'.join(line.rstrip() for line in image.read_text().splitlines()) + '\n')
print('Updated motion_profile.svg and current_envelope.svg')
