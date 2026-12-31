;; What Clojure scripts of the model find ready, as `bank`. Runs in the sandbox, like everything they do.
(ns bank
  (:refer-clojure :exclude [read])
  (:require [babashka.process :as p]
            [cheshire.core :as json]
            [clojure.string :as str]))

(defn sh
  "Runs a bash command: {:out \"...\" :exit 0}. What it says on stderr is in :out too."
  [command]
  (let [r @(p/process ["bash" "-c" command] {:out :string :err :out :in ""})]
    {:out (str/trimr (:out r)) :exit (:exit r)}))

(defn- hand [tool args]
  (let [r @(p/process ["/bloodbank" "inside"]
                      {:in (json/generate-string {:tool tool :args (json/generate-string args) :max 1000000})
                       :out :string :err :inherit})]
    (if (zero? (:exit r)) (:out r) (throw (ex-info (:out r) {:tool tool})))))

(defn read
  "Text of a file, a PDF or a picture. Options: :from :lines :pages :find."
  [path & {:as options}]
  (hand "read" (merge {:path (str path)} options)))

(defn edit
  "Replaces old by new. old must be there exactly once, or :all true."
  [path old new & {:as options}]
  (hand "edit" (merge {:path (str path) :old old :new new} options)))

(defn tokens "How many tokens a text costs." [text]
  (parse-long (first (str/split (:out @(p/process ["/bloodbank" "tokens"] {:in (str text) :out :string})) #"\t"))))

(defn brief "A long output, shortened without losing problems." ([text] (brief text 2000))
  ([text most] (str/trimr (:out @(p/process ["/bloodbank" "brief" (str most)] {:in (str text) :out :string :err :string})))))

(in-ns 'user)
(require '[babashka.fs :as fs] '[cheshire.core :as json] '[clojure.string :as str] '[clojure.java.shell :as sh])
(alias 'bank 'bank)
