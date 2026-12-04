# Plot construction, interaction and rheology

Sources: `PlotViewMixin.SubplotSetup` through `_setup_machine_plots`, cursor/tool
helpers in [plot_view.py](../plot_view.py), [plot_tools.py](../plot_tools.py),
[plot_icons.py](../plot_icons.py), [rheology.py](../rheology.py).

2026-10-20: Live and `CycleReview` share these methods. `ToolViewBox.interaction`
points to its owning view; tool state is no longer class-global. Comparison tabs
overlay selected cycles in channel colors, with style/opacity distinguishing
records. A focus selector determines which cycle cursor/viscosity calculations
use. Its frozen geometry and units are used; missing legacy geometry gives no
viscosity result. Comparison closing resets graphics connections before deletion.

## Routing and geometry

Plot lists are indexed by the **configured analog index**, not CH number.
`_plot_indices_of_category` combines the sensor category with `plot_channels`.
`plotDataItem_lst[i][0]` is the live curve; `item_target[i]` locates its owning
PlotItem or side ViewBox for ghost insertion. `y_axis_groups` holds
`(range_setter, [channel_indices])` so channels sharing units share Y scaling.

| Tab/layout | Axes and routing |
| --- | --- |
| Mold shared | Temperature on native left (red), pressure on side right (blue). Both axes exist even when one category is absent. |
| Mold separate | One plot per selected temp/pressure channel, grid columns `ceil(sqrt(n))`. |
| Machine shared | Position native left (purple), flow extra left (green/teal), machine pressure right (orange). Optional side axes built when their types exist. |
| Machine separate | One plot per selected machine channel, same grid scheme. |
| No selected variables | Placeholder text; nothing is acquired differently. |

Machine shared layout explicitly names `pos_screw`, `vel_screw`, `P_machine`;
adding a new registry `machine` category alone does not automatically add a
shared axis. Several ordering constants exist in sensor_types, but this layout
still hardcodes type-specific branches. The conversion table order is separately
P/flow/position, matching default channel order.

`_add_side_viewbox` links X and synchronizes geometry with the main plot through
a stored `sigResized` closure. It registers the side view as a Y buddy and
retains both closure and ViewBox for reset/relayout. `_resync_side_axes` must
follow `_relayout_canvas` after rebuilding plots without a window resize.
The latter resizes the scene's central item to the viewport and activates its
layout. A QWidget width nudge was specifically found unreliable on Windows.

Reset removes side views/children first, clears both canvases, resets mappings,
readouts, arrays, ghosts and cursor references, then reconstructs per-channel
lists. Keeping old `plotDataItem_lst[i][0]` would draw into a dead scene item.

## Ranges and live state

Continuous plots show a rolling display window but keep full session data.
Triggered plots show all points of the current cycle and ghosts of all accepted
past cycles. X range begins at zero and grows to longest cycle ×1.05 across
the session; continuous X follows visible first/last times with 2% padding.

Historical Y extrema expand for every stored value, with 10% margin each side
(`y_margin_factor=1.2`). Constant values get 10% of absolute value or ±1 at zero.
Extrema span the session, including rejected cycles' values. Home restores
cached automatic ranges, not an arbitrary user view and not a fresh fit of
only the visible curves.

`_plot_dirty` suppresses repeating graph updates while waiting between cycles,
so user zoom/pan is normally preserved. End/discard does not guarantee a final
live-curve refresh after the last active samples; ghosts use the completed
cycle's full data while cursor interpolation uses last emitted live data.

`_set_plot_live(True)` disables Home/Zoom/Pan/Cursors/Eye, hides coordinate
labels, cancels gestures, clears modal tools and restores automatic ranges.
On returning still, tools are enabled if either tab has plots. Eye is a
persistent preference, independent of mutually exclusive Zoom/Pan/Cursors.

## Mouse tools and cursors

`ToolViewBox.interaction` holds its owning Live/Review view, whose tool mode and
cursor handler are independent of other views. Only left-drag with Pan or Zoom selected is
handled. Wheel zoom is explicitly swallowed. Native context menus and
autorange buttons are disabled. Side ViewBoxes ignore mouse events, and primary
Y range changes map proportionally to each buddy's independent Y span.

Cursors are restricted to Mold tab: left-click sets t1, right-click t2,
middle-click deletes both. Each selected time is mirrored into an InfiniteLine
on every Mold subplot; drag synchronization uses a re-entry guard. Machine-tab
clicks do not move them.

`_set_cursor_lines_shown` controls visibility **and movability** and refreshes
the readings. Switching tools hides lines without deleting positions. It runs
after every tool toggle because programmatic mutual exclusion blocks the other
button's signals. On entering live, `_cursor_tool_was_on` remembers Cursors;
returning still restores them. Next/reset destroys positions along with plots.

Coordinate labels at the bottom-right show pointer X and each axis's mapped Y
coordinate, **not nearest measured curve values**. They update on scene mouse
movement, disappear outside the plot and while live, and show one Y per axis.

## Δt, ΔP and apparent viscosity

With Cursors on and both lines placed:

1. Sort positions: `t_lo`, `t_hi`; `dt = t_hi - t_lo`.
2. `_pressure_drop_at(t_hi)` selects plotted category `moldP` channels, uses
   `np.interp` on `_last_plot_x/_last_plot_y`, returns `max(P)-min(P)`.
3. Require >=2 pressure curves, >=2 samples, and `t_hi` inside displayed X.
   This is an unsigned spread among **all** plotted cavity pressures, not a
   configured upstream/downstream pair, and excludes ghost curves.
4. Call pure `apparent_viscosity(dt, dp, L_mm, Rc_mm)` and display η. Δt can still
   display when ΔP is unavailable; turning the tool off blanks all three.

Geometry defaults `L=100 mm`, `Rc=1.5 mm`; `A=πRc²=7.06858 mm²` is derived.

```text
Q         = A * L / dt                 mm³/s
tau       = dp_bar * 100000 * Rc/(2L)  Pa
gamma_dot = 4Q / (π Rc³)              1/s
eta       = tau / gamma_dot           Pa·s
```

`Rheology` is a namedtuple in that order. For dt=1 s, dp=100 bar and default
geometry, η=281.25 Pa·s (offline checked). The viscosity tooltip also shows Q,
tau, shear rate and geometry. The model is apparent Newtonian wall shear rate;
no Rabinowitsch correction is implemented.

Missing dt/dp, failed float conversion, nonpositive dt/L/Rc return None. Negative
dp is not rejected by the pure helper (GUI supplies a nonnegative spread), and
NaN/infinity are not explicitly checked. Viscosity is a GUI calculation only:
not saved to CSV, sent by MQTT, or charted automatically in Grafana.

## Ghosts and arrows

Every accepted cycle creates a faint width-1 copy on each plotted channel axis
(alpha 80). The current accepted cycle has a ghost too, underneath its live
curve until replaced. Eye toggles all ghost visibility; it does not free memory
or change export. There is no isolated previous-cycle browser.

Arrow creation helpers exist for both tabs' first plots. However, current
GraphThread emits arrows only in non-cycle mode, while `trigger_mode='None'`
causes `read_trigger_high` to return None. Thus normal configurations do not
exercise the advertised continuous-trigger-arrow path. Do not infer working
arrows merely from helper names or old docstrings.
