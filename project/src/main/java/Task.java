public class Task {

    private final String title;
    private Label label;

    public Task(String title, Label label) {
        this.title = title;
        this.label = label;
    }

    public String getTitle() {
        return title;
    }

    // &begin[Labels]
    public Label getLabel() {
        return label;
    }
    // &end[Labels]

    // &begin[AssignLabel,RemoveLabel]
    public void setLabel(Label label) {
        this.label = label;
    }
    // &end[AssignLabel,RemoveLabel]
}
