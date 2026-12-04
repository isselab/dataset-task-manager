import javafx.application.Platform;
import javafx.collections.FXCollections;
import javafx.geometry.Insets;
import javafx.scene.Parent;
import javafx.scene.control.Button;
import javafx.scene.control.ComboBox;
import javafx.scene.control.ScrollPane;
import javafx.scene.control.TextField;
import javafx.scene.layout.BorderPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;
import javafx.util.StringConverter;

public class MainController {

    private final TaskService taskService;
    private final LabelService labelService;
    private final VBox taskBox = new VBox(8);
    private final BorderPane view = new BorderPane();

    public MainController(TaskService taskService, LabelService labelService) {
        this.taskService = taskService;
        this.labelService = labelService;

        javafx.scene.control.Label title = new javafx.scene.control.Label("Task Manager");
        title.getStyleClass().add("app-title");

        view.setTop(new VBox(10, title, buildToolbar(), buildLabelCreator()));
        view.setCenter(new ScrollPane(taskBox));
        view.setPadding(new Insets(24));
        view.getStyleClass().add("app-root");
        refresh();
    }

    public Parent getView() {
        return view;
    }

    // &begin[CreateTask]
    private HBox buildToolbar() {
        Button add = new Button("New task");
        add.setOnAction(event -> {
            new TaskDialogController(labelService).show().ifPresent(result -> {
                taskService.addTask(result.title(), result.label());
                refresh();
            });
        });
        return new HBox(10, add);
    }
    // &end[CreateTask]

    // &begin[CreateLabel]
    private HBox buildLabelCreator() {
        TextField input = new TextField();
        input.setPromptText("New label");
        HBox.setHgrow(input, Priority.ALWAYS);
        Button add = new Button("Create label");
        add.setOnAction(event -> {
            labelService.createLabel(input.getText());
            input.clear();
            refresh();
        });
        return new HBox(10, input, add);
    }
    // &end[CreateLabel]

    private void refresh() {
        taskBox.getChildren().clear();
        for (Task task : taskService.getTasks()) {
            taskBox.getChildren().add(buildTaskRow(task));
        }
    }

    private HBox buildTaskRow(Task task) {
        javafx.scene.control.Label name = new javafx.scene.control.Label(task.getTitle());
        name.setMaxWidth(Double.MAX_VALUE);
        HBox.setHgrow(name, Priority.ALWAYS);

        // &begin[ShowLabel]
        javafx.scene.control.Label badge = new javafx.scene.control.Label(
                task.getLabel() == null ? "No label" : task.getLabel().getName());
        badge.getStyleClass().add("task-label");
        // &end[ShowLabel]

        // &begin[AssignLabel]
        ComboBox<Label> picker = new ComboBox<>(FXCollections.observableArrayList(labelService.getLabels()));
        picker.setPromptText("Choose label");
        picker.setConverter(new StringConverter<>() {
            @Override
            public String toString(Label label) {
                return label == null ? "" : label.getName();
            }

            @Override
            public Label fromString(String text) {
                return null;
            }
        });
        picker.setValue(task.getLabel());
        picker.setOnAction(event -> {
            Label chosen = picker.getValue();
            if (chosen != null && chosen != task.getLabel()) {
                labelService.assignLabel(task, chosen);
                Platform.runLater(this::refresh);
            }
        });
        // &end[AssignLabel]

        // &begin[RemoveLabel]
        Button remove = new Button("Remove label");
        remove.setDisable(task.getLabel() == null);
        remove.setOnAction(event -> {
            labelService.removeLabel(task);
            refresh();
        });
        // &end[RemoveLabel]

        return new HBox(10, name, badge, picker, remove); // &line[ShowLabel,AssignLabel,RemoveLabel]
    }
}
