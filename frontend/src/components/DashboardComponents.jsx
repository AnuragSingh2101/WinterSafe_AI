import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

function getAqiTone(category = "") {
  const key = category.toLowerCase();
  if (key.includes("good") || key.includes("satisfactory")) {
    return { dot: "#5cb082", label: "Good" };
  }
  if (key.includes("moderate")) {
    return { dot: "#d4a24c", label: "Moderate" };
  }
  if (key.includes("very poor") || key.includes("severe")) {
    return { dot: "#c44d62", label: "Severe" };
  }
  if (key.includes("poor")) {
    return { dot: "#d46a5b", label: "Poor" };
  }
  return { dot: "#8fa0a7", label: category || "Unavailable" };
}

function getPollutantSignal(name, value) {
  if (value === null || value === undefined) return "#a8a49c";
  if (name === "PM2.5") return value > 60 ? "#b85042" : value > 30 ? "#b8842a" : "#3d8b63";
  if (name === "PM10") return value > 100 ? "#b85042" : value > 50 ? "#b8842a" : "#3d8b63";
  return value > 100 ? "#b85042" : value > 50 ? "#b8842a" : "#3d8b63";
}

function formatHourLabel(ts) {
  if (!ts) return "";
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return String(ts).slice(11, 16);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
}

export const BrandMark = () => (
  <svg width="16" height="16" viewBox="0 0 20 20" fill="none" aria-hidden="true">
    <path
      d="M2 13.5C5.2 9 7.8 9 10 11.5C12.2 14 14.8 9.5 18 5.5"
      stroke="#5fb0bb"
      strokeWidth="1.6"
      strokeLinecap="square"
    />
    <line x1="2" y1="16.5" x2="18" y2="16.5" stroke="#8fa0a7" strokeWidth="1" />
  </svg>
);

export const Header = ({ location, lastUpdated }) => (
  <header className="border-b border-white/10">
    <div className="mx-auto flex h-14 max-w-[1360px] items-center justify-between px-5 sm:px-8 lg:px-12">
      <div className="flex items-center gap-3">
        <BrandMark />
        <span className="text-[13px] font-medium tracking-[0.02em] text-[#eef2f3]">
          WinterSafe AI
        </span>
        <span className="hidden text-white/20 sm:inline">/</span>
        <span className="hidden text-[12px] text-[#8fa0a7] sm:inline">
          Atmospheric Field Atlas
        </span>
      </div>

      <div className="flex items-center gap-4 font-mono-num text-[11px] text-[#8fa0a7]">
        {location && (
          <span className="inline-flex items-center gap-1.5 text-[#eef2f3]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#5fb0bb]" />
            {location}
          </span>
        )}
        <span>{lastUpdated ? `Updated ${lastUpdated}` : "Live Open-Meteo"}</span>
      </div>
    </div>
  </header>
);

export const CityMonograph = ({
  location,
  coordinates,
  aqi,
  category,
  scale,
  pollutant,
  weather,
}) => {
  const numericAqi = typeof aqi === "number" ? aqi : Number(aqi);
  const hasNumeric = Number.isFinite(numericAqi);
  const tone = getAqiTone(category);
  const pct = hasNumeric ? Math.max(2, Math.min(100, (numericAqi / 400) * 100)) : 0;

  const coordText =
    coordinates?.latitude != null && coordinates?.longitude != null
      ? `${Number(coordinates.latitude).toFixed(2)}° N · ${Number(coordinates.longitude).toFixed(2)}° E`
      : null;

  const weatherItems = [
    { label: "Temperature", value: weather?.temperature, unit: "°C" },
    { label: "Humidity", value: weather?.humidity, unit: "%" },
    { label: "Wind speed", value: weather?.wind_speed, unit: "m/s" },
    { label: "Precipitation", value: weather?.precipitation_probability, unit: "%" },
  ];

  return (
    <div className="reveal border-t border-white/10 pt-8 pb-10">
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-end">
        <div className="lg:col-span-7">
          <div className="mb-2 flex flex-wrap items-center gap-3 font-mono-num text-[11px] text-[#8fa0a7]">
            {coordText && <span>{coordText}</span>}
            {coordText && <span className="text-white/20">·</span>}
            <span>{scale || "US AQI"} · Open-Meteo model forecast</span>
          </div>
          <h1 className="font-editorial text-[56px] leading-[0.95] tracking-[-0.02em] text-[#eef2f3] sm:text-[72px] lg:text-[84px]">
            {location}
          </h1>
          <div className="mt-5 flex flex-wrap items-center gap-6 text-[13px]">
            <span className="inline-flex items-center gap-2 text-[#eef2f3]">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: tone.dot }}
              />
              {category || "Unavailable"}
            </span>
            <span className="text-[#8fa0a7]">
              Dominant pollutant:{" "}
              <span className="font-mono-num text-[#eef2f3]">
                {pollutant || "—"}
              </span>
            </span>
          </div>
        </div>

        <div className="lg:col-span-5 lg:border-l lg:border-white/10 lg:pl-10">
          <div className="flex items-baseline justify-between gap-4">
            <span className="text-[12px] text-[#8fa0a7]">Air quality index</span>
            <span className="font-mono-num text-[11px] text-[#8fa0a7]">0 – 400+</span>
          </div>
          <div className="mt-1 font-mono-num text-[64px] font-medium leading-none tracking-[-0.04em] text-[#eef2f3] sm:text-[76px]">
            {hasNumeric ? Math.round(numericAqi) : "—"}
          </div>

          <div className="mt-5 h-[2px] w-full bg-white/15">
            <div
              className="h-full transition-[width] duration-500"
              style={{ width: `${pct}%`, backgroundColor: tone.dot }}
            />
          </div>
          <div className="mt-2 flex justify-between font-mono-num text-[10px] text-[#7c8e96]">
            <span>Good</span>
            <span>Moderate</span>
            <span>Poor</span>
            <span>Severe</span>
          </div>
        </div>
      </div>

      <div className="mt-10 grid grid-cols-2 gap-6 border-t border-white/10 pt-6 sm:grid-cols-4">
        {weatherItems.map((item) => {
          const hasValue = item.value !== null && item.value !== undefined;
          return (
            <div key={item.label}>
              <div className="text-[11px] text-[#8fa0a7]">{item.label}</div>
              <div className="mt-1 font-mono-num text-[22px] font-medium text-[#eef2f3]">
                {hasValue ? item.value : "—"}
                {hasValue && (
                  <span className="ml-1 text-[12px] font-normal text-[#8fa0a7]">
                    {item.unit}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const PollutantLedger = ({ currentHour }) => {
  const items = [
    { name: "PM2.5", value: currentHour?.pm25?.value ?? null, unit: "µg/m³" },
    { name: "PM10", value: currentHour?.pm10?.value ?? null, unit: "µg/m³" },
    { name: "NO2", value: currentHour?.no2?.value ?? null, unit: "µg/m³" },
    { name: "CO", value: currentHour?.co?.value ?? null, unit: "mg/m³" },
    { name: "SO2", value: currentHour?.so2?.value ?? null, unit: "µg/m³" },
    { name: "O3", value: currentHour?.o3?.value ?? null, unit: "µg/m³" },
  ];

  return (
    <section className="border-b border-[#d8d3c9]">
      <div className="grid grid-cols-2 divide-y divide-[#d8d3c9] sm:grid-cols-3 lg:grid-cols-6 lg:divide-y-0 lg:divide-x">
        {items.map((item) => {
          const hasValue =
            item.value !== null &&
            item.value !== undefined &&
            Number.isFinite(Number(item.value));
          const signal = getPollutantSignal(item.name, hasValue ? Number(item.value) : null);

          return (
            <div key={item.name} className="py-5 pr-4 lg:px-5 lg:first:pl-0">
              <div className="flex items-center gap-2 text-[11px] font-medium text-[#6c706b]">
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: signal }}
                />
                <span>{item.name}</span>
              </div>
              <div className="mt-2 font-mono-num text-[22px] font-medium text-[#161819]">
                {hasValue ? Number(item.value).toFixed(1) : "—"}
                {hasValue && (
                  <span className="ml-1 text-[11px] font-normal text-[#6c706b]">
                    {item.unit}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
};

export const PollutionForecastChart = ({ data }) => {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center border border-[#d8d3c9] text-[13px] text-[#6c706b]">
        No forecast data available
      </div>
    );
  }

  const chartData = data.slice(0, 24).map((entry) => ({
    time: formatHourLabel(entry.timestamp),
    pm25: entry.pm25?.value ?? null,
    pm10: entry.pm10?.value ?? null,
  }));

  return (
    <div>
      <div className="mb-5 flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-editorial text-[32px] leading-none text-[#161819]">
          24-hour particulate trend
        </h2>
        <div className="flex items-center gap-5 font-mono-num text-[11px] text-[#6c706b]">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-[2px] w-3 bg-[#1d6f7a]" /> PM2.5
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-[2px] w-3 bg-[#b8842a]" /> PM10
          </span>
        </div>
      </div>

      <div className="h-[300px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
            <CartesianGrid stroke="#dedad1" strokeDasharray="2 4" vertical={false} />
            <XAxis
              dataKey="time"
              tick={{ fill: "#6c706b", fontSize: 11 }}
              axisLine={{ stroke: "#d8d3c9" }}
              tickLine={false}
              interval={3}
            />
            <YAxis
              tick={{ fill: "#6c706b", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0d1417",
                border: "1px solid rgba(255,255,255,0.12)",
                borderRadius: 2,
                color: "#eef2f3",
                fontSize: 12,
              }}
            />
            <Line
              type="monotone"
              dataKey="pm25"
              name="PM2.5 (µg/m³)"
              stroke="#1d6f7a"
              strokeWidth={2}
              dot={false}
              connectNulls
            />
            <Line
              type="monotone"
              dataKey="pm10"
              name="PM10 (µg/m³)"
              stroke="#b8842a"
              strokeWidth={1.6}
              dot={false}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

export const RecommendationSection = ({ windows, activity }) => {
  if (!windows || windows.length === 0) {
    return (
      <div className="py-6 text-[13px] text-[#6c706b]">
        No clear-air windows returned for {activity}.
      </div>
    );
  }

  return (
    <div>
      <div className="mb-5">
        <p className="font-mono-num text-[11px] text-[#6c706b]">
          Profile · {activity}
        </p>
        <h2 className="font-editorial mt-1 text-[32px] leading-none text-[#161819]">
          Best windows
        </h2>
      </div>

      <div className="divide-y divide-[#d8d3c9]">
        {windows.slice(0, 5).map((window, idx) => {
          const score = Number(window.score ?? 0);
          const start = formatHourLabel(window.start_time);
          return (
            <div key={window.rank ?? idx} className="py-4 first:pt-0">
              <div className="flex items-baseline justify-between gap-3">
                <div className="flex items-baseline gap-2.5">
                  <span className="font-mono-num text-[11px] text-[#6c706b]">
                    0{window.rank ?? idx + 1}
                  </span>
                  <span className="font-mono-num text-[14px] font-medium text-[#161819]">
                    {start || "Window"}
                  </span>
                </div>
                <span className="font-mono-num text-[18px] font-medium text-[#1d6f7a]">
                  {score.toFixed(0)}
                  <span className="text-[11px] font-normal text-[#6c706b]">/100</span>
                </span>
              </div>
              <div className="mt-2 h-[2px] w-full bg-[#e3dfd6]">
                <div
                  className="h-full bg-[#1d6f7a]"
                  style={{ width: `${Math.max(4, Math.min(100, score))}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const ActivitySelector = ({ activity, setActivity, disabled }) => {
  const activities = ["walking", "jogging", "cycling", "general"];

  return (
    <div
      className="inline-flex border border-white/20 bg-white/[0.03] p-0.5"
      role="group"
      aria-label="Activity profile"
    >
      {activities.map((act) => {
        const isActive = activity === act;
        return (
          <button
            key={act}
            type="button"
            disabled={disabled}
            aria-pressed={isActive}
            onClick={() => setActivity(act)}
            className={`px-3.5 py-2 text-[12px] font-medium capitalize transition-colors ${
              isActive
                ? "bg-[#eef2f3] text-[#0d1417]"
                : "text-[#8fa0a7] hover:text-[#eef2f3]"
            } disabled:opacity-50`}
          >
            {act}
          </button>
        );
      })}
    </div>
  );
};

export const RecommendationReasons = ({ reasons }) => {
  if (!reasons || reasons.length === 0) return null;

  return (
    <ul className="grid grid-cols-1 gap-x-8 gap-y-2 text-[13px] text-[#4a4f52] sm:grid-cols-2 lg:grid-cols-3">
      {reasons.map((reason, idx) => (
        <li key={idx} className="flex items-start gap-2.5">
          <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[#1d6f7a]" />
          <span>{reason}</span>
        </li>
      ))}
    </ul>
  );
};
