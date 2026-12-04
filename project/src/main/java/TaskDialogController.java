import java.util.Optional;
import javafx.collections.FXCollections;
import javafx.scene.control.ButtonType;
import javafx.scene.control.ComboBox;
import javafx.scene.control.Dialog;
import javafx.scene.control.TextField;
import javafx.scene.layout.VBox;
import javafx.util.StringConverter;

/** Dialog for creating a task, optionally with an existing label. */
public class TaskDialogController {

    public record Result(String title, Label label) { }

    private final LabelService labelService;

    public TaskDialogController(LabelService labelService) {
        this.labelService = labelService;
    }

    public Optional<Result> show() {
        Dialog<Result> dialog = new Dialog<>();
        dialog.setTitle("New task");
        dialog.getDialogPane().getButtonTypes().addAll(ButtonType.OK, ButtonType.CANCEL);

        TextField titleField = new TextField();
        titleField.setPromptText("Task title");

        // &begin[AssignLabel]
        ComboBox<Label> picker = new ComboBox<>(FXCollections.observableArrayList(labelService.getLabels()));
        picker.setPromptText("No label");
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
        // &end[AssignLabel]

        dialog.getDialogPane().setContent(new VBox(10, titleField, picker)); // &line[AssignLabel]
        dialog.setResultConverter(button ->
                button == ButtonType.OK ? new Result(titleField.getText(), picker.getValue()) : null); // &line[AssignLabel]
        return dialog.showAndWait();
    }
}
