import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class TaskService {

    private final List<Task> tasks = new ArrayList<>();
    private final LabelService labelService;
    private final JsonTaskPersistence persistence;

    public TaskService(LabelService labelService, JsonTaskPersistence persistence) {
        this.labelService = labelService;
        this.persistence = persistence;
        labelService.setChangeListener(this::save);
        load();
    }

    public List<Task> getTasks() {
        return Collections.unmodifiableList(tasks);
    }

    // &begin[CreateTask]
    public Task addTask(String title, Label label) {
        String clean = title == null ? "" : title.replaceAll("\\s+", " ").trim();
        if (clean.isEmpty()) {
            return null;
        }
        Task task = new Task(clean, label);
        tasks.add(task);
        save(); // &line[TaskPersistence]
        return task;
    }
    // &end[CreateTask]

    // &begin[TaskPersistence,LabelPersistence]
    private void load() {
        JsonTaskPersistence.Snapshot snapshot = persistence.load();
        labelService.replaceAll(snapshot.labels());
        tasks.addAll(snapshot.tasks());
    }

    private void save() {
        persistence.save(labelService.getLabels(), tasks);
    }
    // &end[TaskPersistence,LabelPersistence]
}
