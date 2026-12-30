"""Only the two direction annotations differ from the 600 dpi reference design."""
def apply(fig):
    changed=[]
    for a in fig.axes[0].texts:
        if a.get_text() in ('Upstream','Downstream'):
            _,y=a.get_position()
            if a.get_text()=='Downstream':
                # Start the printed label to the right of (a) |Hx|, as in Fig. 4.
                # Only the text anchor changes; the arrow tip remains on the outlet.
                a.set_position((131.5,y));a.set_ha('left')
            else:
                a.set_position((158.6,y));a.set_ha('right')
            a.set_fontsize(10.5);changed.append(a.get_text())
    if sorted(changed)!=['Downstream','Upstream']:raise ValueError(changed)
    fig.canvas.draw();return changed

