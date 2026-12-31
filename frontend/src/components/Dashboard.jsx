import React, { useRef, useState } from "react";
import { apiClient, formatApiError } from "../config/api";
import {
  Header,
  CityMonograph,
  PollutantLedger,
  PollutionForecastChart,
  RecommendationSection,
  ActivitySelector,
  RecommendationReasons,
} from "./DashboardComponents";

const PRESET_CITIES = ["Delhi", "Mumbai", "Bengaluru", "Kolkata", "Jaipur"];

export const Dashboard = () => {
  const [city, setCity] = useState("");
  const [activeCity, setActiveCity] = useState("");
  const [activity, setActivity] = useState("general");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [aqiData, setAqiData] = useState(null);
  const [weatherData, setWeatherData] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [lastUpdated, setLastUpdated] = useState(null);
  const fetchControllerRef = useRef(null);

  const [question, setQuestion] = useState("");
  const [assistantLoading, setAssistantLoading] = useState(false);
  const [assistantReply, setAssistantReply] = useState(null);
  const [assistantProvider, setAssistantProvider] = useState(null);

  const fetchData = async (cityName, selectedActivity = activity) => {
    const trimmed = cityName.trim();
    if (!trimmed) return;

    if (fetchControllerRef.current) {
      fetchControllerRef.current.abort();
    }
    const controller = new AbortController();
    fetchControllerRef.current = controller;

    setLoading(true);
    setError(null);
    setCity(trimmed);

    try {
      const [aqResponse, wxResponse, recResponse] = await Promise.all([
        apiClient.get("/air-quality", {
          params: { city: trimmed },
          signal: controller.signal,
        }),
        apiClient.get("/weather", {
          params: { city: trimmed },
          signal: controller.signal,
        }),
        apiClient.get("/recommendations", {
          params: { city: trimmed, activity: selectedActivity },
          signal: controller.signal,
        }),
      ]);

      if (controller.signal.aborted) return;

      setAqiData(aqResponse.data);
      setWeatherData(wxResponse.data);
      setRecommendations(recResponse.data.recommendation_windows || []);
      setActiveCity(aqResponse.data?.location || trimmed);
      setLastUpdated(
        new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
      );
    } catch (err) {
      if (err.code === "ERR_CANCELED" || controller.signal.aborted) return;
      setError(formatApiError(err, "Could not fetch environmental data."));
    } finally {
      if (fetchControllerRef.current === controller) {
        setLoading(false);
      }
    }
  };

  const handleActivityChange = (nextActivity) => {
    setActivity(nextActivity);
    if (activeCity) {
      fetchData(activeCity, nextActivity);
    }
  };

  const handleAskAssistant = async (e) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) return;

    setAssistantLoading(true);
    try {
      const currentHourData = aqiData?.hourly_data?.[0];
      const context = aqiData
        ? {
            location: activeCity,
            aqi_info: currentHourData?.aqi_info || aqiData?.aqi_info || {},
            pollutants: {
              pm25: currentHourData?.pm25 ?? null,
              pm10: currentHourData?.pm10 ?? null,
              no2: currentHourData?.no2 ?? null,
              co: currentHourData?.co ?? null,
              so2: currentHourData?.so2 ?? null,
              o3: currentHourData?.o3 ?? null,
            },
            weather: weatherData?.hourly_data?.[0]?.metrics || weatherData?.metrics || {},
            recommendation_windows: recommendations.slice(0, 3),
          }
        : null;

      const res = await apiClient.post("/assistant", {
        question: trimmed,
        activity,
        context,
      });
      setAssistantReply(res.data?.answer || "No response received.");
      setAssistantProvider(res.data?.provider || "template");
    } catch (err) {
      setAssistantReply(
        formatApiError(
          err,
          "Assistant is unavailable right now. Please confirm the backend is running."
        )
      );
      setAssistantProvider(null);
    } finally {
      setAssistantLoading(false);
    }
  };

  const currentHour = aqiData?.hourly_data?.[0];
  const currentAqi = currentHour?.aqi_info || aqiData?.aqi_info || {};
  const currentWeather = weatherData?.hourly_data?.[0]?.metrics || weatherData?.metrics || {};
  const hasData = Boolean(aqiData);

  return (
    <div className="min-h-screen bg-[#f4f2ee] text-[#161819]">
      {/* DARK ATMOSPHERIC BAND */}
      <div className="atmospheric-surface text-[#eef2f3]">
        <Header location={activeCity} lastUpdated={lastUpdated} />

        <div className="mx-auto max-w-[1360px] px-5 sm:px-8 lg:px-12">
          {!hasData && (
            <div className="reveal pt-14 pb-10 lg:pt-20 lg:pb-12">
              <div className="max-w-[780px]">
                <p className="font-mono-num mb-4 text-[11px] text-[#5fb0bb]">
                  Open-Meteo · Hourly air quality &amp; weather
                </p>
                <h1 className="font-editorial text-[52px] leading-[0.98] tracking-[-0.02em] text-[#eef2f3] sm:text-[68px] lg:text-[82px]">
                  Winter air, read by the hour.
                </h1>
                <p className="mt-5 max-w-[560px] text-[15px] leading-relaxed text-[#a6b5bc]">
                  Track live pollutant concentrations across Indian cities and find the clearest hourly windows for walking, jogging, or cycling.
                </p>
              </div>
            </div>
          )}

          {/* Integrated search & activity toolbar */}
          <div className="flex flex-col gap-5 border-t border-white/10 py-6 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <form
                className="flex w-full max-w-[440px] gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  fetchData(city);
                }}
              >
                <input
                  type="text"
                  className="dark-input flex-1"
                  placeholder="Search a city (Delhi, Mumbai, Jaipur)"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  disabled={loading}
                  aria-label="City name"
                />
                <button
                  type="submit"
                  className="dark-btn-primary shrink-0"
                  disabled={loading || !city.trim()}
                >
                  {loading ? "Loading…" : "Inspect"}
                </button>
              </form>

              <div className="flex flex-wrap items-center gap-3 text-[12px]">
                {PRESET_CITIES.map((preset) => {
                  const isActive = activeCity.toLowerCase() === preset.toLowerCase();
                  return (
                    <button
                      key={preset}
                      type="button"
                      disabled={loading}
                      onClick={() => fetchData(preset)}
                      className={`transition-colors ${
                        isActive
                          ? "text-[#5fb0bb]"
                          : "text-[#8fa0a7] hover:text-[#eef2f3]"
                      }`}
                    >
                      {preset}
                    </button>
                  );
                })}
              </div>
            </div>

            <ActivitySelector
              activity={activity}
              setActivity={handleActivityChange}
              disabled={loading}
            />
          </div>

          {error && (
            <div
              role="alert"
              className="mb-8 flex flex-wrap items-center justify-between gap-3 border border-[#c44d62]/50 bg-[#922d3f]/20 px-4 py-3 text-[13px] text-[#f3cfd5]"
            >
              <span>{error}</span>
              {city.trim() && (
                <button
                  type="button"
                  onClick={() => fetchData(city)}
                  disabled={loading}
                  className="border-b border-[#f3cfd5] text-[12px] font-medium text-[#f3cfd5]"
                >
                  Retry
                </button>
              )}
            </div>
          )}

          {hasData && (
            <CityMonograph
              location={activeCity}
              coordinates={aqiData?.coordinates}
              aqi={currentAqi.aqi}
              category={currentAqi.category}
              scale={currentAqi.scale}
              pollutant={currentAqi.pollutant}
              weather={currentWeather}
            />
          )}
        </div>
      </div>

      {/* LIGHT ARCHIVAL PAPER LEDGER */}
      <main className="mx-auto max-w-[1360px] px-5 sm:px-8 lg:px-12">
        {!hasData ? (
          <section className="grid grid-cols-1 divide-y divide-[#d8d3c9] py-12 md:grid-cols-3 md:divide-y-0 md:divide-x">
            <div className="py-6 md:py-2 md:pr-10">
              <span className="font-editorial text-[36px] leading-none text-[#1d6f7a]">01</span>
              <h2 className="mt-3 text-[15px] font-medium text-[#161819]">
                Six-pollutant readout
              </h2>
              <p className="mt-1.5 text-[13px] leading-relaxed text-[#6c706b]">
                Hourly PM2.5, PM10, NO₂, CO, SO₂, and O₃ concentrations sourced directly from Open-Meteo.
              </p>
            </div>
            <div className="py-6 md:px-10 md:py-2">
              <span className="font-editorial text-[36px] leading-none text-[#1d6f7a]">02</span>
              <h2 className="mt-3 text-[15px] font-medium text-[#161819]">
                Weather-aligned forecast
              </h2>
              <p className="mt-1.5 text-[13px] leading-relaxed text-[#6c706b]">
                Temperature, humidity, wind speed, and precipitation matched hour for hour against air quality.
              </p>
            </div>
            <div className="py-6 md:py-2 md:pl-10">
              <span className="font-editorial text-[36px] leading-none text-[#1d6f7a]">03</span>
              <h2 className="mt-3 text-[15px] font-medium text-[#161819]">
                Activity-weighted windows
              </h2>
              <p className="mt-1.5 text-[13px] leading-relaxed text-[#6c706b]">
                Transparent 0–100 suitability scores adjusted for walking, cycling, or high-exertion jogging.
              </p>
            </div>
          </section>
        ) : (
          <div className="reveal">
            <PollutantLedger currentHour={currentHour} />

            <section className="grid grid-cols-1 gap-12 py-12 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <PollutionForecastChart data={aqiData?.hourly_data} />
              </div>
              <div className="lg:col-span-4 lg:border-l lg:border-[#d8d3c9] lg:pl-10">
                <RecommendationSection windows={recommendations} activity={activity} />
              </div>
            </section>

            {recommendations.length > 0 && recommendations[0]?.reasons?.length > 0 && (
              <section className="border-t border-[#d8d3c9] py-8">
                <h3 className="mb-4 text-[12px] font-medium text-[#4a4f52]">
                  Why the top window scored highest
                </h3>
                <RecommendationReasons reasons={recommendations[0].reasons} />
              </section>
            )}
          </div>
        )}
      </main>

      {/* DARK FIELD DISPATCH / ASSISTANT */}
      <section className="mt-4 bg-[#141d21] text-[#eef2f3]">
        <div className="mx-auto max-w-[1360px] px-5 py-12 sm:px-8 lg:px-12">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-end">
            <div className="lg:col-span-4">
              <p className="font-mono-num text-[11px] text-[#5fb0bb]">
                Field dispatch · Template engine
              </p>
              <h2 className="font-editorial mt-1.5 text-[36px] leading-none text-[#eef2f3]">
                Ask the assistant
              </h2>
            </div>

            <div className="lg:col-span-8">
              <form className="flex flex-col gap-2 sm:flex-row" onSubmit={handleAskAssistant}>
                <input
                  type="text"
                  className="dark-input flex-1"
                  placeholder="When is the best time for a walk in Delhi?"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  disabled={assistantLoading}
                  aria-label="Ask the environmental assistant"
                />
                <button
                  type="submit"
                  className="dark-btn-primary shrink-0"
                  disabled={assistantLoading || !question.trim()}
                >
                  {assistantLoading ? "Sending…" : "Ask"}
                </button>
              </form>

              {assistantReply && (
                <div className="mt-4 border-l border-[#5fb0bb] pl-4">
                  <p className="font-mono-num mb-1 text-[10px] uppercase tracking-wider text-[#5fb0bb]">
                    {assistantProvider === "gemini"
                      ? "Response via Gemini API"
                      : "Response via deterministic template engine"}
                  </p>
                  <p className="text-[13px] leading-relaxed text-[#c6d2d7]">
                    {assistantReply}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* ARCHIVAL COLOPHON FOOTER */}
      <footer className="bg-[#f4f2ee] text-[#6c706b]">
        <div className="mx-auto flex max-w-[1360px] flex-col gap-2 px-5 py-6 text-[12px] sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:px-12">
          <span className="font-mono-num">
            WinterSafe AI · Data: Open-Meteo · Updated: {lastUpdated || "—"}
          </span>
          <span>
            Scores are comparative planning aids, not health or medical safety guarantees.
          </span>
        </div>
      </footer>
    </div>
  );
};
