"""rev3 close-up of the HOMELYLIFE EA120-12V cradle (floor of the fixed half)."""
import ebox_rev3 as E
md, M = E.md, E.M
clip = E.box(-140, 150, 150, 271, 0, 40)
body = E.fixed_box().intersect(clip)
parts = [("ebox", "ebox_body", body)] + [t for t in E.vis_parts() if t[1] in ("homelylife_ea120_12v_10a", "buck_24_5v_5a", "dc_bus_terminals")]
parts_nomod = [("ebox", "ebox_body", body)]
for name, plist, fn in (("with", parts, "ebox_ea120_cradle.png"), ("empty", parts_nomod, "ebox_ea120_cradle_empty.png")):
    fig, ax, note = md._fig3d(plist, ((20, 150), (170, 270), (0, 45)), (42, -35),
                              "electronics box rev3  ·  HOMELYLIFE EA120-12V cradle, floor cut at z 40 (%s the module)" % name,
                              "Held by its body: 2 rails with airflow windows, 2 rest ribs (zip-tie tunnel between), 2 back stops, floor vents, one zip tie.\nTerminal ends face the front / back wall.",
                              tol=0.3, size=(13, 9))
    if name == "with":
        note((69, 229, 26), "EA120-12V 46 × 32 × 18", (60, 60))
        note((121, 230, 20), "24→5 V buck", (50, 10))
    fig.savefig(E.REN / fn, dpi=140, facecolor=E.CREAM); E.plt.close(fig)
    print("wrote", fn)
