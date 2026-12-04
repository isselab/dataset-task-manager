import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Stores labels and tasks (including each task's label) as JSON. */
public class JsonTaskPersistence {

    public record Snapshot(List<Label> labels, List<Task> tasks) { }

    private final Path file;

    public JsonTaskPersistence(Path file) {
        this.file = file;
    }

    public Snapshot load() {
        List<Label> labels = new ArrayList<>();
        List<Task> tasks = new ArrayList<>();
        if (!Files.exists(file)) {
            return new Snapshot(labels, tasks);
        }
        try {
            Object parsed = new Parser(Files.readString(file, StandardCharsets.UTF_8)).parse();
            Map<String, Label> byName = new HashMap<>();
            Map<?, ?> root = (Map<?, ?>) parsed;
            for (Object name : (List<?>) root.get("labels")) {
                Label label = new Label((String) name);
                labels.add(label);
                byName.put(label.getName(), label);
            }
            for (Object entry : (List<?>) root.get("tasks")) {
                Map<?, ?> task = (Map<?, ?>) entry;
                tasks.add(new Task((String) task.get("title"), byName.get((String) task.get("label"))));
            }
        } catch (IOException | RuntimeException e) {
            System.err.println("Could not load data: " + e.getMessage());
            labels.clear();
            tasks.clear();
        }
        return new Snapshot(labels, tasks);
    }

    public void save(List<Label> labels, List<Task> tasks) {
        StringBuilder json = new StringBuilder("{\n  \"labels\": [");
        for (int i = 0; i < labels.size(); i++) {
            json.append(i == 0 ? "" : ", ").append(quote(labels.get(i).getName()));
        }
        json.append("],\n  \"tasks\": [");
        for (int i = 0; i < tasks.size(); i++) {
            Task task = tasks.get(i);
            json.append(i == 0 ? "\n" : ",\n")
                .append("    {\"title\": ").append(quote(task.getTitle()))
                .append(", \"label\": ").append(task.getLabel() == null ? "null" : quote(task.getLabel().getName()))
                .append("}");
        }
        json.append("\n  ]\n}\n");
        try {
            Files.createDirectories(file.getParent());
            Files.writeString(file, json.toString(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            System.err.println("Could not save data: " + e.getMessage());
        }
    }

    private static String quote(String text) {
        StringBuilder out = new StringBuilder("\"");
        for (char c : text.toCharArray()) {
            if (c == '"' || c == '\\') {
                out.append('\\').append(c);
            } else if (c < 0x20) {
                out.append(String.format("\\u%04x", (int) c));
            } else {
                out.append(c);
            }
        }
        return out.append('"').toString();
    }

    /** Minimal JSON reader: objects, arrays, strings and null. */
    private static final class Parser {
        private final String s;
        private int i;

        Parser(String s) {
            this.s = s;
        }

        Object parse() {
            skip();
            char c = s.charAt(i);
            if (c == '{') {
                i++;
                Map<String, Object> map = new LinkedHashMap<>();
                skip();
                if (s.charAt(i) == '}') {
                    i++;
                    return map;
                }
                while (true) {
                    skip();
                    String key = string();
                    skip();
                    i++;
                    map.put(key, parse());
                    skip();
                    if (s.charAt(i++) == '}') {
                        return map;
                    }
                }
            }
            if (c == '[') {
                i++;
                List<Object> list = new ArrayList<>();
                skip();
                if (s.charAt(i) == ']') {
                    i++;
                    return list;
                }
                while (true) {
                    list.add(parse());
                    skip();
                    if (s.charAt(i++) == ']') {
                        return list;
                    }
                }
            }
            if (c == '"') {
                return string();
            }
            if (s.startsWith("null", i)) {
                i += 4;
                return null;
            }
            throw new IllegalStateException("Unexpected JSON at " + i);
        }

        private String string() {
            i++;
            StringBuilder out = new StringBuilder();
            char c;
            while ((c = s.charAt(i++)) != '"') {
                if (c != '\\') {
                    out.append(c);
                    continue;
                }
                char e = s.charAt(i++);
                switch (e) {
                    case 'n' -> out.append('\n');
                    case 't' -> out.append('\t');
                    case 'r' -> out.append('\r');
                    case 'u' -> {
                        out.append((char) Integer.parseInt(s.substring(i, i + 4), 16));
                        i += 4;
                    }
                    default -> out.append(e);
                }
            }
            return out.toString();
        }

        private void skip() {
            while (i < s.length() && Character.isWhitespace(s.charAt(i))) {
                i++;
            }
        }
    }
}
