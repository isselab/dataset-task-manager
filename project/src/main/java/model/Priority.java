package model;

public enum Priority {
    LOW, MEDIUM, HIGH;

    public static Priority parse(String value) {
        for (Priority priority : values()) {
            if (priority.name().equalsIgnoreCase(value)) return priority;
        }
        return MEDIUM;
    }
}
