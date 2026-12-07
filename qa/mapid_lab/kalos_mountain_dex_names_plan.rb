# Detached name-table candidate; no Settings or game load hooks here.
require_relative "kalos_mountain_dex_migration_plan"

module MountainDexNamesQA
  TITLE_KEY = "Mountain Kalos Pokédex".freeze

  def self.plan(layout:, active_bytes:, stock_names:, profile_slots:)
    unless layout.instance_of?(MountainDexMigrationQA::Layout) && layout.frozen? &&
           active_bytes.instance_of?(String) && stock_names.instance_of?(Array)
      raise MountainDexMigrationQA::Refused, "unverified labels or layout"
    end
    legacy = layout.old_regional_count
    current = layout.current_regional_count
    digest = Digest::SHA256.hexdigest(active_bytes)
    legacy_layout = digest == MountainDexMigrationQA::Layout::LEGACY_SHA
    current_layout = digest == MountainDexMigrationQA::Layout::APPEND_SHA
    unless (legacy_layout || current_layout) && stock_names.length == legacy + 1
      raise MountainDexMigrationQA::Refused, "unknown active table or stock label count"
    end
    count = legacy_layout ? legacy : current
    unless profile_slots.instance_of?(Integer) && profile_slots == count + 1
      raise MountainDexMigrationQA::Refused, "profile must match the active compiled table before opening UI"
    end
    labels = stock_names.take(legacy)
    national = stock_names.fetch(legacy)
    unless labels.all? { |item|
      item.instance_of?(Array) && item.length == 2 && valid_label?(item[0]) &&
        item[1].instance_of?(Integer) && item[1] >= 0
    } && valid_label?(national)
      raise MountainDexMigrationQA::Refused, "unexpected shape of exact stock labels"
    end
    copy = labels.map { |item| [item[0].dup, item[1]] }
    return copy + [national.dup] if legacy_layout

    # Plain String deliberately means the stock area screen follows the player's
    # current world region; a [title, 35] tuple would claim world-region ID 35.
    mountain = block_given? ? yield(TITLE_KEY) : nil
    unless valid_label?(mountain) && mountain != national && labels.none? { |row| row[0] == mountain }
      raise MountainDexMigrationQA::Refused, "missing or ambiguous Mountain label"
    end
    copy + [mountain.dup, national.dup]
  end

  def self.valid_label?(value)
    value.instance_of?(String) && value.valid_encoding? && !value.strip.empty?
  end
  private_class_method :valid_label?
end
