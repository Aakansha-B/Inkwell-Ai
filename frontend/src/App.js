import { useEffect, useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import axios from "axios";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Toaster, toast } from "@/components/ui/sonner";
import {
  Loader2,
  Sparkles,
  BookOpenText,
  FileText,
  Megaphone,
  ScrollText,
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const contentTypeMeta = {
  story: {
    label: "Story",
    icon: BookOpenText,
    description: "Narrative writing with a clear arc.",
  },
  speech: {
    label: "Speech",
    icon: Megaphone,
    description: "Spoken-style content for talks and presentations.",
  },
  article: {
    label: "Article / Blog",
    icon: FileText,
    description: "Explanatory and informative content.",
  },
  overview: {
    label: "Overview",
    icon: ScrollText,
    description: "High-level summary of a topic.",
  },
  marketing: {
    label: "Marketing Copy",
    icon: Sparkles,
    description: "Conversion-focused copy for campaigns.",
  },
};

const Home = () => {
  const [topic, setTopic] = useState("");
  const [contentType, setContentType] = useState("article");
  const [tone, setTone] = useState("neutral");
  const [length, setLength] = useState("medium");
  const [audience, setAudience] = useState("general");
  const [language, setLanguage] = useState("English");

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [output, setOutput] = useState(null);
  const [drafts, setDrafts] = useState([]);
  const [activeTab, setActiveTab] = useState("structured");

  const helloWorldApi = async () => {
    try {
      const response = await axios.get(`${API}/`);
      // eslint-disable-next-line no-console
      console.log("Backend status:", response.data.message);
    } catch (e) {
      // eslint-disable-next-line no-console
      console.error(e, "errored out requesting /api");
    }
  };

  const fetchDrafts = async () => {
    try {
      const res = await axios.get(`${API}/drafts?limit=5`);
      setDrafts(res.data || []);
    } catch (e) {
      // ignore silently for now
    }
  };

  useEffect(() => {
    helloWorldApi();
    fetchDrafts();
  }, []);

  const handleGenerate = async () => {
    if (!topic.trim()) {
      setError("Please enter a topic first.");
      toast.error("Please enter a topic before generating.");
      return;
    }

    setIsLoading(true);
    setError("");

    try {
      const payload = {
        topic,
        content_type: contentType,
        tone,
        length,
        audience,
        language,
      };

      const res = await axios.post(`${API}/generate`, payload);
      setOutput(res.data);
      toast.success("Content generated successfully.");
      fetchDrafts();
    } catch (e) {
      const message =
        e?.response?.data?.detail ||
        "Something went wrong while generating content.";
      setError(message);
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

  const meta = contentTypeMeta[contentType];
  const Icon = meta?.icon || FileText;

  return (
    <div
      className="inkwell-app"
      data-testid="inkwell-app-root"
    >
      <div className="inkwell-shell">
        <header
          className="inkwell-header"
          data-testid="inkwell-header"
        >
          <div className="inkwell-logo-block">
            <div
              className="inkwell-logo-mark"
              data-testid="inkwell-logo-mark"
            >
              <Sparkles className="inkwell-logo-icon" />
            </div>
            <div className="inkwell-logo-text">
              <h1
                className="inkwell-title"
                data-testid="app-title"
              >
                Inkwell AI
              </h1>
              <p
                className="inkwell-subtitle"
                data-testid="app-subtitle"
              >
                Turn any topic into a polished story, speech, or article in seconds.
              </p>
            </div>
          </div>
          <div className="inkwell-header-meta">
            <Badge
              variant="outline"
              data-testid="beta-badge"
            >
              Student Project · Portfolio Ready
            </Badge>
          </div>
        </header>

        <main
          className="inkwell-main"
          data-testid="inkwell-main-area"
        >
          <section className="inkwell-grid">
            <Card
              className="inkwell-card inkwell-card-input"
              data-testid="input-panel"
            >
              <CardHeader className="inkwell-card-header">
                <CardTitle
                  className="inkwell-card-title"
                  data-testid="input-panel-title"
                >
                  Describe what you want to write
                </CardTitle>
                <CardDescription
                  className="inkwell-card-description"
                  data-testid="input-panel-description"
                >
                  Pick a content type, add context, and Inkwell AI will craft a
                  structured draft for you.
                </CardDescription>
              </CardHeader>
              <CardContent className="inkwell-card-content">
                <div className="inkwell-field-group">
                  <Label
                    htmlFor="topic"
                    className="inkwell-field-label"
                    data-testid="topic-label"
                  >
                    Topic
                  </Label>
                  <Textarea
                    id="topic"
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    placeholder="E.g. The importance of digital privacy for college students"
                    rows={4}
                    data-testid="topic-textarea"
                  />
                </div>

                <div className="inkwell-field-row">
                  <div className="inkwell-field-col">
                    <Label
                      className="inkwell-field-label"
                      data-testid="content-type-label"
                    >
                      Content type
                    </Label>
                    <Select
                      value={contentType}
                      onValueChange={setContentType}
                    >
                      <SelectTrigger data-testid="content-type-select-trigger">
                        <SelectValue placeholder="Select type" />
                      </SelectTrigger>
                      <SelectContent data-testid="content-type-select-content">
                        <SelectItem
                          value="story"
                          data-testid="content-type-story"
                        >
                          Story
                        </SelectItem>
                        <SelectItem
                          value="speech"
                          data-testid="content-type-speech"
                        >
                          Speech
                        </SelectItem>
                        <SelectItem
                          value="article"
                          data-testid="content-type-article"
                        >
                          Article / Blog
                        </SelectItem>
                        <SelectItem
                          value="overview"
                          data-testid="content-type-overview"
                        >
                          Overview
                        </SelectItem>
                        <SelectItem
                          value="marketing"
                          data-testid="content-type-marketing"
                        >
                          Marketing copy
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="inkwell-field-col">
                    <Label
                      className="inkwell-field-label"
                      data-testid="tone-label"
                    >
                      Tone
                    </Label>
                    <Select
                      value={tone}
                      onValueChange={setTone}
                    >
                      <SelectTrigger data-testid="tone-select-trigger">
                        <SelectValue placeholder="Select tone" />
                      </SelectTrigger>
                      <SelectContent data-testid="tone-select-content">
                        <SelectItem
                          value="neutral"
                          data-testid="tone-neutral"
                        >
                          Neutral
                        </SelectItem>
                        <SelectItem
                          value="formal"
                          data-testid="tone-formal"
                        >
                          Formal
                        </SelectItem>
                        <SelectItem
                          value="casual"
                          data-testid="tone-casual"
                        >
                          Casual
                        </SelectItem>
                        <SelectItem
                          value="inspirational"
                          data-testid="tone-inspirational"
                        >
                          Inspirational
                        </SelectItem>
                        <SelectItem
                          value="persuasive"
                          data-testid="tone-persuasive"
                        >
                          Persuasive
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="inkwell-field-row">
                  <div className="inkwell-field-col">
                    <Label
                      className="inkwell-field-label"
                      data-testid="length-label"
                    >
                      Length
                    </Label>
                    <Select
                      value={length}
                      onValueChange={setLength}
                    >
                      <SelectTrigger data-testid="length-select-trigger">
                        <SelectValue placeholder="Select length" />
                      </SelectTrigger>
                      <SelectContent data-testid="length-select-content">
                        <SelectItem
                          value="short"
                          data-testid="length-short"
                        >
                          Short (~400 words)
                        </SelectItem>
                        <SelectItem
                          value="medium"
                          data-testid="length-medium"
                        >
                          Medium (~800 words)
                        </SelectItem>
                        <SelectItem
                          value="long"
                          data-testid="length-long"
                        >
                          Long (~1200+ words)
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="inkwell-field-col">
                    <Label
                      htmlFor="audience"
                      className="inkwell-field-label"
                      data-testid="audience-label"
                    >
                      Audience
                    </Label>
                    <Input
                      id="audience"
                      value={audience}
                      onChange={(e) => setAudience(e.target.value)}
                      placeholder="E.g. first-year CS students"
                      data-testid="audience-input"
                    />
                  </div>
                </div>

                <div className="inkwell-field-row inkwell-field-row-bottom">
                  <div className="inkwell-field-col">
                    <Label
                      className="inkwell-field-label"
                      data-testid="language-label"
                    >
                      Language
                    </Label>
                    <Select
                      value={language}
                      onValueChange={setLanguage}
                    >
                      <SelectTrigger data-testid="language-select-trigger">
                        <SelectValue placeholder="Select language" />
                      </SelectTrigger>
                      <SelectContent data-testid="language-select-content">
                        <SelectItem
                          value="English"
                          data-testid="language-english"
                        >
                          English
                        </SelectItem>
                        <SelectItem
                          value="Hindi"
                          data-testid="language-hindi"
                        >
                          Hindi
                        </SelectItem>
                        <SelectItem
                          value="Spanish"
                          data-testid="language-spanish"
                        >
                          Spanish
                        </SelectItem>
                        <SelectItem
                          value="French"
                          data-testid="language-french"
                        >
                          French
                        </SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="inkwell-generate-wrap">
                    <Button
                      type="button"
                      onClick={handleGenerate}
                      disabled={isLoading}
                      className="inkwell-generate-button"
                      data-testid="generate-button"
                    >
                      {isLoading ? (
                        <>
                          <Loader2 className="inkwell-spinner" />
                          Generating...
                        </>
                      ) : (
                        <>
                          <Sparkles className="inkwell-generate-icon" />
                          Generate draft
                        </>
                      )}
                    </Button>
                  </div>
                </div>

                {error && (
                  <p
                    className="inkwell-error-text"
                    data-testid="error-message"
                  >
                    {error}
                  </p>
                )}
              </CardContent>
            </Card>

            <Card
              className="inkwell-card inkwell-card-output"
              data-testid="output-panel"
            >
              <CardHeader className="inkwell-card-header inkwell-card-header-output">
                <div className="inkwell-output-header-main">
                  <div className="inkwell-output-type-chip">
                    <span
                      className="inkwell-output-icon-wrap"
                      data-testid="content-type-icon"
                    >
                      <Icon className="inkwell-output-icon" />
                    </span>
                    <div className="inkwell-output-type-text">
                      <span
                        className="inkwell-output-type-label"
                        data-testid="content-type-label-chip"
                      >
                        {meta?.label}
                      </span>
                      <span
                        className="inkwell-output-type-description"
                        data-testid="content-type-description"
                      >
                        {meta?.description}
                      </span>
                    </div>
                  </div>
                  {output?.created_at && (
                    <span
                      className="inkwell-output-timestamp"
                      data-testid="output-timestamp"
                    >
                      Draft generated just now
                    </span>
                  )}
                </div>
              </CardHeader>
              <CardContent className="inkwell-card-content inkwell-card-content-output">
                {!output && !isLoading && (
                  <div
                    className="inkwell-placeholder"
                    data-testid="output-placeholder"
                  >
                    <p className="inkwell-placeholder-title">
                      Your AI-crafted draft will appear here.
                    </p>
                    <p className="inkwell-placeholder-subtitle">
                      Start by entering a topic on the left, choose a content type, and
                      click <span className="inkwell-highlight">Generate draft</span>.
                    </p>
                  </div>
                )}

                {isLoading && (
                  <div
                    className="inkwell-loading"
                    data-testid="output-loading-state"
                  >
                    <Loader2 className="inkwell-loading-icon" />
                    <p className="inkwell-loading-text">Inkwell AI is writing...</p>
                  </div>
                )}

                {output && !isLoading && (
                  <Tabs
                    value={activeTab}
                    onValueChange={setActiveTab}
                    className="inkwell-tabs"
                    data-testid="output-tabs"
                  >
                    <TabsList
                      className="inkwell-tabs-list"
                      data-testid="output-tabs-list"
                    >
                      <TabsTrigger
                        value="structured"
                        data-testid="tab-structured"
                      >
                        Structured view
                      </TabsTrigger>
                      <TabsTrigger
                        value="raw"
                        data-testid="tab-raw"
                      >
                        Raw JSON
                      </TabsTrigger>
                    </TabsList>

                    <TabsContent
                      value="structured"
                      className="inkwell-tab-content"
                      data-testid="tab-content-structured"
                    >
                      <ScrollArea className="inkwell-scroll-area">
                        <article
                          className="inkwell-article"
                          data-testid="structured-output-article"
                        >
                          {output.topic && (
                            <h2
                              className="inkwell-output-title"
                              data-testid="output-title"
                            >
                              {output.topic}
                            </h2>
                          )}

                          {Array.isArray(output.sections) &&
                            output.sections.map((section, index) => (
                              <section
                                key={section.heading + index}
                                className="inkwell-output-section"
                                data-testid={`output-section-${index}`}
                              >
                                <h3 className="inkwell-output-section-heading">
                                  {section.heading}
                                </h3>
                                <p className="inkwell-output-section-text">
                                  {section.content}
                                </p>
                              </section>
                            ))}
                        </article>
                      </ScrollArea>
                    </TabsContent>

                    <TabsContent
                      value="raw"
                      className="inkwell-tab-content"
                      data-testid="tab-content-raw"
                    >
                      <ScrollArea className="inkwell-scroll-area inkwell-scroll-area-raw">
                        <pre className="inkwell-pre" data-testid="raw-json-output">
                          {JSON.stringify(output, null, 2)}
                        </pre>
                      </ScrollArea>
                    </TabsContent>
                  </Tabs>
                )}
              </CardContent>
            </Card>
          </section>

          <section
            className="inkwell-drafts-section"
            data-testid="drafts-section"
          >
            <Card className="inkwell-card inkwell-card-drafts">
              <CardHeader className="inkwell-card-header">
                <CardTitle
                  className="inkwell-card-title"
                  data-testid="drafts-title"
                >
                  Recent drafts
                </CardTitle>
                <CardDescription
                  className="inkwell-card-description"
                  data-testid="drafts-description"
                >
                  A quick snapshot of your latest AI-generated pieces (stored in
                  MongoDB).
                </CardDescription>
              </CardHeader>
              <CardContent className="inkwell-card-content inkwell-card-content-drafts">
                {drafts.length === 0 && (
                  <p
                    className="inkwell-drafts-empty"
                    data-testid="drafts-empty-state"
                  >
                    No drafts yet. Generate something to see it appear here.
                  </p>
                )}
                {drafts.length > 0 && (
                  <ul
                    className="inkwell-drafts-list"
                    data-testid="drafts-list"
                  >
                    {drafts.map((draft) => (
                      <li
                        key={draft.id}
                        className="inkwell-draft-item"
                        data-testid={`draft-item-${draft.id}`}
                      >
                        <div className="inkwell-draft-main">
                          <p className="inkwell-draft-topic">
                            {draft.topic?.length > 80
                              ? `${draft.topic.slice(0, 77)}...`
                              : draft.topic}
                          </p>
                          <p className="inkwell-draft-meta">
                            <span>{draft.content_type}</span>
                            {draft.language && <span> · {draft.language}</span>}
                          </p>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </section>
        </main>

        <footer
          className="inkwell-footer"
          data-testid="inkwell-footer"
        >
          <p
            className="inkwell-footer-text"
            data-testid="inkwell-footer-text"
          >
            Built as a final-year Computer Science project · FastAPI · React · MongoDB
          </p>
        </footer>
      </div>
      <Toaster
        richColors
        position="top-right"
      />
    </div>
  );
};

function App() {
  return (
    <div className="App" data-testid="app-container">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;
