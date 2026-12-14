
window.renderDumbbellChart = function(data) {

    const container = d3.select("#custom-d3-chart");

    if (container.empty()) return;

    container.selectAll("*").remove();

    if (!data || data.length === 0) {
        container.append("p").text("No install data available.");
        return;
    }

    const formatNumber = d3.format(",.0f");
    const freeColor = "#377EB8";
    const paidColor = "#E69F00";

    // Prepare data by category
    const grouped = d3.rollup(
        data,
        values => {
            const result = {};

            values.forEach(d => {
                const value = Number(d["Median Installs"]);

                if (Number.isFinite(value) && value > 0) {
                    result[d.Type] = value;
                }
            });

            return result;
        },
        d => d.Category
    );

    let chartData = Array.from(grouped, ([category, values]) => ({
        Category: category,
        Free: values.Free,
        Paid: values.Paid
    }));

    chartData.sort((a, b) => {
        const avgA = d3.mean([a.Free, a.Paid].filter(v => v != null));
        const avgB = d3.mean([b.Free, b.Paid].filter(v => v != null));
        return avgB - avgA;
    });

    if (chartData.length === 0) {
        container.append("p").text("No valid install counts available.");
        return;
    }

    // Chart dimensions
    const margin = {
        top: 65,
        right: 55,
        bottom: 75,
        left: 175
    };

    const width = Math.max(
        650,
        container.node().getBoundingClientRect().width
    );

    const rowHeight = 55;
    const innerHeight = chartData.length * rowHeight;
    const height = innerHeight + margin.top + margin.bottom;
    const innerWidth = width - margin.left - margin.right;

    // SVG
    const svg = container.append("svg")
        .attr("width", "100%")
        .attr("height", height)
        .attr("viewBox", `0 0 ${width} ${height}`)
        .style("font-family", "Arial, sans-serif")
        .style("overflow", "visible");

    const chart = svg.append("g")
        .attr("transform", `translate(${margin.left},${margin.top})`);

    // Scales
    const values = chartData.flatMap(d =>
        [d.Free, d.Paid].filter(v => v != null && v > 0)
    );

    const minimum = d3.min(values);
    const maximum = d3.max(values);

    const x = d3.scaleLog()
        .domain([
            Math.max(1, minimum * 0.7),
            Math.max(10, maximum * 1.4)
        ])
        .range([0, innerWidth])
        .nice();

    const y = d3.scaleBand()
        .domain(chartData.map(d => d.Category))
        .range([0, innerHeight])
        .padding(0.4);

    // Grid lines
    chart.append("g")
        .call(
            d3.axisBottom(x)
                .ticks(6, "~s")
                .tickSize(innerHeight)
                .tickFormat("")
        )
        .call(g => g.select(".domain").remove())
        .call(g => g.selectAll("line")
            .attr("stroke", "#e5e5e5")
            .attr("stroke-dasharray", "2,3")
        );

    // X axis
    chart.append("g")
        .attr("transform", `translate(0,${innerHeight})`)
        .call(d3.axisBottom(x).ticks(6, "~s"));

    // Y axis
    chart.append("g")
        .call(d3.axisLeft(y));

    // Axis title
    svg.append("text")
        .attr("x", margin.left + innerWidth / 2)
        .attr("y", height - 18)
        .attr("text-anchor", "middle")
        .attr("font-size", "13px")
        .text("Approximate Median Installs (Log Scale)");

    // Tooltip group
    const tooltip = chart.append("g")
        .attr("class", "chart-tooltip")
        .style("display", "none")
        .style("pointer-events", "none");

    const tooltipRect = tooltip.append("rect")
        .attr("fill", "#ffffff")
        .attr("stroke", "#999999")
        .attr("stroke-width", 1)
        .attr("rx", 6)
        .attr("ry", 6)
        .style("filter", "drop-shadow(0px 2px 4px rgba(0,0,0,0.18))");

    const tooltipText = tooltip.append("text")
        .attr("font-size", 12)
        .attr("fill", "#222222");

    function showTooltip(event, lines) {

        const [mouseX, mouseY] = d3.pointer(event, chart.node());

        const paddingX = 13;
        const paddingY = 12;
        const lineHeight = 19;

        tooltipText.selectAll("*").remove();

        // Add tooltip text
        lines.forEach((line, index) => {
            tooltipText.append("tspan")
                .attr("x", 0)
                .attr("dy", index === 0 ? 0 : lineHeight)
                .attr("font-weight", line.bold ? "bold" : "normal")
                .attr("fill", line.color || "#222222")
                .text(line.text);
        });

        // Measure text
        const textBounds = tooltipText.node().getBBox();

        const boxWidth = textBounds.width + paddingX * 2;
        const boxHeight = textBounds.height + paddingY * 2;

        // Position tooltip beside cursor
        let tooltipX = mouseX + 15;
        let tooltipY = mouseY + 15;

        if (tooltipX + boxWidth > innerWidth) {
            tooltipX = mouseX - boxWidth - 15;
        }

        if (tooltipY + boxHeight > innerHeight) {
            tooltipY = mouseY - boxHeight - 15;
        }

        tooltipX = Math.max(0, Math.min(tooltipX, innerWidth - boxWidth));
        tooltipY = Math.max(0, Math.min(tooltipY, innerHeight - boxHeight));

        // Position text with consistent padding
        tooltipText
            .attr("transform", `translate(${paddingX},${paddingY - textBounds.y})`);

        // Draw background
        tooltipRect
            .attr("x", 0)
            .attr("y", 0)
            .attr("width", boxWidth)
            .attr("height", boxHeight);

        // Position and bring tooltip to the front
        tooltip
            .attr("transform", `translate(${tooltipX},${tooltipY})`)
            .style("display", null)
            .raise();
    }

    function hideTooltip() {
        tooltip.style("display", "none");
    }

    // Categories with both Free and Paid values
    const comparisons = chartData.filter(d =>
        d.Free != null && d.Paid != null
    );

    // Connecting lines
    const lines = chart.selectAll(".dumbbell-line")
        .data(comparisons)
        .join("line")
        .attr("class", "dumbbell-line")
        .attr("x1", d => x(Math.min(d.Free, d.Paid)))
        .attr("x2", d => x(Math.max(d.Free, d.Paid)))
        .attr("y1", d => y(d.Category) + y.bandwidth() / 2)
        .attr("y2", d => y(d.Category) + y.bandwidth() / 2)
        .attr("stroke", "#999999")
        .attr("stroke-width", 3);

    // Invisible wider hover targets for connecting lines
    chart.selectAll(".line-hover")
        .data(comparisons)
        .join("line")
        .attr("class", "line-hover")
        .attr("x1", d => x(Math.min(d.Free, d.Paid)))
        .attr("x2", d => x(Math.max(d.Free, d.Paid)))
        .attr("y1", d => y(d.Category) + y.bandwidth() / 2)
        .attr("y2", d => y(d.Category) + y.bandwidth() / 2)
        .attr("stroke", "transparent")
        .attr("stroke-width", 18)
        .attr("pointer-events", "stroke")
        .style("cursor", "pointer")
        .on("mouseenter", function(event, d) {

            lines
                .filter(line => line.Category === d.Category)
                .attr("stroke", "#555555")
                .attr("stroke-width", 5);

            const difference = Math.abs(d.Free - d.Paid);
            const higher = d.Free > d.Paid ? "Free" : "Paid";

            showTooltip(event, [
                { text: d.Category, bold: true },
                { text: "Free apps: " + formatNumber(d.Free), color: freeColor },
                { text: "Paid apps: " + formatNumber(d.Paid), color: paidColor },
                { text: "Difference: " + formatNumber(difference), bold: true },
                { text: "Higher median: " + higher }
            ]);
        })
        .on("mousemove", function(event, d) {

            const difference = Math.abs(d.Free - d.Paid);
            const higher = d.Free > d.Paid ? "Free" : "Paid";

            showTooltip(event, [
                { text: d.Category, bold: true },
                { text: "Free apps: " + formatNumber(d.Free), color: freeColor },
                { text: "Paid apps: " + formatNumber(d.Paid), color: paidColor },
                { text: "Difference: " + formatNumber(difference), bold: true },
                { text: "Higher median: " + higher }
            ]);
        })
        .on("mouseleave", function(event, d) {

            lines
                .filter(line => line.Category === d.Category)
                .attr("stroke", "#999999")
                .attr("stroke-width", 3);

            hideTooltip();
        });

    // Prepare individual dots
    const points = chartData.flatMap(d => {
        const result = [];

        if (d.Free != null) {
            result.push({
                Category: d.Category,
                Type: "Free",
                Installs: d.Free
            });
        }

        if (d.Paid != null) {
            result.push({
                Category: d.Category,
                Type: "Paid",
                Installs: d.Paid
            });
        }

        return result;
    });

    // Draw dots
    chart.selectAll(".install-point")
        .data(points)
        .join("circle")
        .attr("class", "install-point")
        .attr("cx", d => x(d.Installs))
        .attr("cy", d => y(d.Category) + y.bandwidth() / 2)
        .attr("r", 7)
        .attr("fill", d =>
            d.Type === "Free" ? freeColor : paidColor
        )
        .attr("stroke", "white")
        .attr("stroke-width", 1.5)
        .style("cursor", "pointer")
        .on("mouseenter", function(event, d) {

            d3.select(this)
                .attr("r", 9)
                .attr("stroke", "#333333")
                .attr("stroke-width", 2);

            const color = d.Type === "Free" ? freeColor : paidColor;

            showTooltip(event, [
                { text: d.Category, bold: true },
                { text: "App type: " + d.Type, color: color },
                { text: "Approximate median installs:", bold: true },
                { text: formatNumber(d.Installs) }
            ]);
        })
        .on("mousemove", function(event, d) {

            const color = d.Type === "Free" ? freeColor : paidColor;

            showTooltip(event, [
                { text: d.Category, bold: true },
                { text: "App type: " + d.Type, color: color },
                { text: "Approximate median installs:", bold: true },
                { text: formatNumber(d.Installs) }
            ]);
        })
        .on("mouseleave", function() {

            d3.select(this)
                .attr("r", 7)
                .attr("stroke", "white")
                .attr("stroke-width", 1.5);

            hideTooltip();
        });

    // Legend
    const legend = svg.append("g")
        .attr("transform", `translate(${margin.left},25)`);

    const legendItems = [
        { label: "Free apps", color: freeColor },
        { label: "Paid apps", color: paidColor }
    ];

    legendItems.forEach((item, index) => {

        const group = legend.append("g")
            .attr("transform", `translate(${index * 125},0)`);

        group.append("circle")
            .attr("cx", 6)
            .attr("cy", 0)
            .attr("r", 6)
            .attr("fill", item.color);

        group.append("text")
            .attr("x", 18)
            .attr("y", 4)
            .attr("font-size", "12px")
            .text(item.label);
    });

};
