/* Shape-preserving PCHIP, using Fritsch–Butland interior slopes and
 * the one-sided endpoint rule documented by scipy.interpolate.PchipInterpolator.
 * https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html
 */
function samplePchip(x, y, subdivisions = 40) {
    const n = x.length;
    const h = x.slice(1).map((value, i) => value - x[i]);
    const secants = h.map((width, i) => (y[i + 1] - y[i]) / width);
    const slopes = Array(n).fill(0);
    function endpoint(h0, h1, d0, d1) {
        let slope = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1);
        if (Math.sign(slope) !== Math.sign(d0)) slope = 0;
        else if (Math.sign(d0) !== Math.sign(d1) && Math.abs(slope) > 3 * Math.abs(d0)) slope = 3 * d0;
        return slope;
    }
    if (n === 2) {
        slopes[0] = slopes[1] = secants[0];
    } else {
        slopes[0] = endpoint(h[0], h[1], secants[0], secants[1]);
        slopes[n - 1] = endpoint(h[n - 2], h[n - 3], secants[n - 2], secants[n - 3]);
        for (let i = 1; i < n - 1; i++) {
            const before = secants[i - 1], after = secants[i];
            if (before === 0 || after === 0 || Math.sign(before) !== Math.sign(after)) continue;
            const w1 = 2 * h[i] + h[i - 1], w2 = h[i] + 2 * h[i - 1];
            slopes[i] = (w1 + w2) / (w1 / before + w2 / after);
        }
    }
    const points = [];
    for (let i = 0; i < n - 1; i++) {
        for (let j = 0; j < subdivisions; j++) {
            const t = j / subdivisions, t2 = t * t, t3 = t2 * t;
            points.push({
                x: x[i] + t * h[i],
                y: (2 * t3 - 3 * t2 + 1) * y[i] + (t3 - 2 * t2 + t) * h[i] * slopes[i]
                    + (-2 * t3 + 3 * t2) * y[i + 1] + (t3 - t2) * h[i] * slopes[i + 1]
            });
        }
    }
    points.push({x: x[n - 1], y: y[n - 1]});
    return points;
}

function buildEnergyProfile(reactionEnergy, activationEnergy) {
    const states = [{name: 'Reactants', short: 'IS', x: 0.35, y: 0}];
    const platforms = [[{x: 0, y: 0}, {x: 0.7, y: 0}]];
    if (activationEnergy !== null) states.push({name: 'Transition State', short: 'TS', x: 1.5, y: activationEnergy});
    if (reactionEnergy !== null) {
        states.push({name: 'Products', short: 'FS', x: 2.65, y: reactionEnergy});
        platforms.push([{x: 2.3, y: reactionEnergy}, {x: 3, y: reactionEnergy}]);
    }
    // Known TS: PCHIP. Missing TS: connect the plateau edges with a straight line.
    const curve = reactionEnergy === null ? [] : activationEnergy === null
        ? [{x: 0.7, y: 0}, {x: 2.3, y: reactionEnergy}]
        : samplePchip([0, 0.7, 1.5, 2.3, 3], [0, 0, activationEnergy, reactionEnergy, reactionEnergy]);
    return {states, platforms, curve};
}
