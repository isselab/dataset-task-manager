package controller;

import model.Subtask;
import model.Tag;
import model.Task;
import model.TaskPriority;
import service.TagService;
import service.TaskService;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.Scene;
import javafx.scene.control.Alert;
import javafx.scene.control.Button;
import javafx.scene.control.ButtonType;
import javafx.scene.control.CheckBox;
import javafx.scene.control.ChoiceBox;
import javafx.scene.control.DatePicker;
import javafx.scene.control.Label;
import javafx.scene.control.ScrollPane;
import javafx.scene.control.TextArea;
import javafx.scene.control.TextField;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Priority;
import javafx.scene.layout.VBox;
import javafx.stage.Modality;
import javafx.stage.Stage;
import javafx.stage.Window;

public final class TaskDetailsController {
    private final TaskService taskService;
    private final TagService tagService;
    private Stage stage;
    private Task task;

    public TaskDetailsController(TaskService taskService, TagService tagService) {
        this.taskService = taskService;
        this.tagService = tagService;
    }

    public void show(Window owner, Task task) {
        this.task = task;
        stage = new Stage();
        stage.initOwner(owner);
        stage.initModality(Modality.WINDOW_MODAL);
        stage.setTitle("Task details");
        Scene scene = new Scene(new ScrollPane(), 560, 640);
        scene.getStylesheets().addAll(owner.getScene().getStylesheets());
        stage.setScene(scene);
        render();
        stage.show();
    }

    private void render() {
        VBox content = new VBox(16, createGeneralSection(), createSchedulingSection(), createTagSection(),
                createSubtasks(), createDangerSection());
        content.setPadding(new Insets(20));
        content.getStyleClass().add("app-root");
        ScrollPane scroll = new ScrollPane(content);
        scroll.setFitToWidth(true);
        stage.getScene().setRoot(scroll);
    }

    private VBox section(String name, javafx.scene.Node... children) {
        Label heading = new Label(name);
        heading.getStyleClass().add("app-title");
        heading.setStyle("-fx-font-size: 16px;");
        VBox box = new VBox(8, heading);
        box.getChildren().addAll(children);
        return box;
    }

    private VBox createGeneralSection() {
        TextField titleInput = new TextField(task.getTitle());
        // &begin[RenameTasks]
        Button rename = new Button("Rename");
        Runnable updateRenameState = () -> rename.setDisable(titleInput.getText().trim().isEmpty());
        titleInput.textProperty().addListener((observable, oldValue, newValue) -> updateRenameState.run());
        rename.setOnAction(event -> {
            if (taskService.renameTask(task, titleInput.getText())) {
                taskService.save();
                render();
            }
        });
        updateRenameState.run();
        // &end[RenameTasks]
        TextArea descriptionInput = new TextArea(task.getDescription());
        descriptionInput.setPrefRowCount(3);
        descriptionInput.setWrapText(true);
        // &begin[EditTaskDescription]
        Button saveDescription = new Button("Save description");
        saveDescription.setOnAction(event -> {
            if (taskService.updateDescription(task, descriptionInput.getText())) {
                taskService.save();
                render();
            }
        });
        // &end[EditTaskDescription]
        CheckBox completed = new CheckBox("Completed");
        completed.setSelected(task.isCompleted());
        completed.setOnAction(event -> {
            task.setCompleted(completed.isSelected());
            taskService.refreshTask(task);
            taskService.save();
            tagService.save();
        });
        // &begin[TaskPriorityLevels]
        ChoiceBox<TaskPriority> prioritySelector = new ChoiceBox<>();
        prioritySelector.getItems().addAll(TaskPriority.values());
        prioritySelector.setValue(task.getPriority());
        prioritySelector.setOnAction(event -> {
            task.setPriority(prioritySelector.getValue());
            taskService.refreshTask(task);
            taskService.save();
            tagService.save();
        });
        // &end[TaskPriorityLevels]
        HBox titleRow = new HBox(8, titleInput, rename); // &line[RenameTasks]
        HBox.setHgrow(titleInput, Priority.ALWAYS);
        HBox statusRow = new HBox(16, completed, new Label("Priority"), prioritySelector); // &line[TaskPriorityLevels]
        statusRow.setAlignment(Pos.CENTER_LEFT);
        return section("General", new Label("Title"), titleRow, new Label("Description"), descriptionInput,
                saveDescription, statusRow); // &line[EditTaskDescription]
    }

    private VBox createSchedulingSection() {
        // &begin[TaskDueDates]
        DatePicker dueDatePicker = new DatePicker(task.getDueDate());
        dueDatePicker.setPromptText("Due date");
        dueDatePicker.setOnAction(event -> {
            task.setDueDate(dueDatePicker.getValue());
            taskService.refreshTask(task);
            taskService.save();
            render();
        });
        Button clearDueDate = new Button("Clear date");
        clearDueDate.setDisable(task.getDueDate() == null);
        clearDueDate.setOnAction(event -> {
            task.setDueDate(null);
            taskService.refreshTask(task);
            taskService.save();
            render();
        });
        Label overdue = new Label("OVERDUE");
        overdue.getStyleClass().add("overdue-label");
        overdue.setVisible(task.isOverdue());
        overdue.setManaged(task.isOverdue());
        HBox row = new HBox(8, dueDatePicker, clearDueDate, overdue);
        row.setAlignment(Pos.CENTER_LEFT);
        // &end[TaskDueDates]
        return section("Due date", row);
    }

    private VBox createTagSection() {
        // &begin[AssignTaskTags]
        HBox chips = new HBox(6);
        chips.setAlignment(Pos.CENTER_LEFT);
        tagService.getTags().stream()
                .filter(tag -> task.getTagIds().contains(tag.id()))
                .forEach(tag -> {
                    Button remove = new Button(tag.name() + "  \u2715");
                    remove.setStyle("-fx-background-color: " + tag.color().replace("0x", "#")
                            + "; -fx-text-fill: white; -fx-background-radius: 10;");
                    remove.setOnAction(event -> {
                        taskService.removeTag(task, tag);
                        taskService.refreshTask(task);
                        taskService.save();
                        tagService.save();
                        render();
                    });
                    chips.getChildren().add(remove);
                });
        ChoiceBox<Tag> selector = new ChoiceBox<>();
        tagService.getTags().stream()
                .filter(tag -> !task.getTagIds().contains(tag.id()))
                .forEach(selector.getItems()::add);
        selector.setConverter(new javafx.util.StringConverter<>() {
            @Override
            public String toString(Tag tag) {
                return tag == null ? "Add tag..." : tag.name();
            }

            @Override
            public Tag fromString(String string) {
                return null;
            }
        });
        selector.setOnAction(event -> {
            Tag tag = selector.getValue();
            if (tag != null) {
                taskService.assignTag(task, tag);
                taskService.refreshTask(task);
                taskService.save();
                tagService.save();
                render();
            }
        });
        // &end[AssignTaskTags]
        return section("Tags", chips, selector);
    }

    // &begin[Subtasks]
    private VBox createSubtasks() {
        VBox content = new VBox(4);
        TextField input = new TextField();
        input.setPromptText("New subtask");
        Button add = new Button("Add");
        // &begin[AddSubtasks]
        Runnable addSubtask = () -> {
            if (taskService.addSubtask(task, input.getText()) != null) {
                input.clear();
                taskService.save();
                render();
            }
        };
        add.setOnAction(event -> addSubtask.run());
        input.setOnAction(event -> addSubtask.run());
        // &end[AddSubtasks]
        HBox form = new HBox(4, input, add);
        HBox.setHgrow(input, Priority.ALWAYS);
        for (Subtask subtask : task.getSubtasks()) {
            TextField title = new TextField(subtask.getTitle());
            CheckBox completed = new CheckBox();
            completed.setSelected(subtask.isCompleted());
            // &begin[CompleteSubtasks,ReopenSubtasks]
            completed.setOnAction(event -> {
                taskService.setSubtaskCompleted(task, subtask, completed.isSelected());
                taskService.save();
            });
            // &end[CompleteSubtasks,ReopenSubtasks]
            Button rename = new Button("Rename");
            // &begin[RenameSubtasks]
            rename.setOnAction(event -> {
                if (taskService.renameSubtask(task, subtask, title.getText())) {
                    taskService.save();
                    render();
                }
            });
            // &end[RenameSubtasks]
            Button delete = new Button("Delete");
            // &begin[DeleteSubtasks]
            delete.setOnAction(event -> {
                if (taskService.deleteSubtask(task, subtask)) {
                    taskService.save();
                    render();
                }
            });
            // &end[DeleteSubtasks]
            HBox subtaskRow = new HBox(4, completed, title, rename, delete);
            HBox.setHgrow(title, Priority.ALWAYS);
            content.getChildren().add(subtaskRow);
        }
        content.getChildren().add(form);
        return section("Subtasks", content);
    }
    // &end[Subtasks]

    private VBox createDangerSection() {
        // &begin[DeleteTasks]
        Button delete = new Button("Delete task");
        delete.setStyle("-fx-text-fill: #b91c1c;");
        delete.setOnAction(event -> {
            Alert confirmation = new Alert(Alert.AlertType.CONFIRMATION,
                    "Delete task \"" + task.getTitle() + "\"?", ButtonType.CANCEL, ButtonType.OK);
            confirmation.setTitle("Delete task");
            confirmation.setHeaderText("Delete this task?");
            confirmation.showAndWait().filter(ButtonType.OK::equals).ifPresent(button -> {
                if (taskService.deleteTask(task)) {
                    taskService.save();
                    tagService.save();
                    stage.close();
                }
            });
        });
        // &end[DeleteTasks]
        return section("Danger zone", delete); // &line[DeleteTasks]
    }
}
