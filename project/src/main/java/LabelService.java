import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class LabelService {

    private final List<Label> labels = new ArrayList<>();
    private Runnable changeListener = () -> { };

    public List<Label> getLabels() {
        return Collections.unmodifiableList(labels);
    }

    // &begin[LabelPersistence]
    public void setChangeListener(Runnable changeListener) {
        this.changeListener = changeListener;
    }

    public void replaceAll(List<Label> loaded) {
        labels.clear();
        labels.addAll(loaded);
    }
    // &end[LabelPersistence]

    // &begin[CreateLabel]
    /** Creates a label, or returns the existing one with the same name so it can be reused. */
    public Label createLabel(String name) {
        String clean = name == null ? "" : name.replaceAll("\\s+", " ").trim();
        if (clean.isEmpty()) {
            return null;
        }
        for (Label existing : labels) {
            if (existing.getName().equalsIgnoreCase(clean)) {
                return existing;
            }
        }
        Label label = new Label(clean);
        labels.add(label);
        changeListener.run(); // &line[LabelPersistence]
        return label;
    }
    // &end[CreateLabel]

    // &begin[AssignLabel]
    public void assignLabel(Task task, Label label) {
        if (!labels.contains(label)) {
            return;
        }
        task.setLabel(label);
        changeListener.run(); // &line[LabelPersistence]
    }
    // &end[AssignLabel]

    // &begin[RemoveLabel]
    public void removeLabel(Task task) {
        task.setLabel(null);
        changeListener.run(); // &line[LabelPersistence]
    }
    // &end[RemoveLabel]
}
