# Pure plan for the exact isolated QA Mountain append. No game/save integration.
require "digest"

module MountainDexMigrationQA
  class Refused < StandardError; end

  class Layout
    LEGACY_SHA = "3c574bcec648e2a3244638dc69035076a5d698033bf7f692bd1c4e3b4cd308d0".freeze
    APPEND_SHA = "647a30aafdcc7854d3daa903104099105204a0ccf78e28b8c13b75e04a656abe".freeze
    attr_reader :old_regional_count, :current_regional_count

    def initialize(legacy, current)
      checks = [
        legacy.instance_of?(String) && current.instance_of?(String),
        Digest::SHA256.hexdigest(legacy) == LEGACY_SHA,
        Digest::SHA256.hexdigest(current) == APPEND_SHA,
        legacy.byteslice(0, 3) == "\x04\x08[".b,
        current.byteslice(0, 3) == "\x04\x08[".b,
        current.byteslice(4, legacy.bytesize - 4) == legacy.byteslice(4, legacy.bytesize - 4)
      ]
      raise Refused, "compiled regional layouts differ from the pinned pair" unless checks.all?
      # Exact compiled pair uses the short positive Marshal integer encoding.
      @old_regional_count = legacy.getbyte(3) - 5
      @current_regional_count = current.getbyte(3) - 5
      unless legacy.getbyte(3).between?(6, 127) && current.getbyte(3).between?(6, 127) &&
             @current_regional_count == @old_regional_count + 1
        raise Refused, "not the one-slot append"
      end
      freeze
    end

    def self.bind(legacy, current)
      unless legacy.instance_of?(String) && current.instance_of?(String)
        raise Refused, "compiled layouts must be bytes"
      end
      new(legacy, current)
    end

    private_class_method :new
  end

  def self.plan(layout:, unlocked:, cursors:, selected:)
    raise Refused, "unverified layout" unless layout.instance_of?(Layout) && layout.frozen?
    unless unlocked.instance_of?(Array) && cursors.instance_of?(Array) && unlocked.length == cursors.length
      raise Refused, "mismatched unlock and cursor schemas"
    end
    unless unlocked.all? { |v| v.equal?(true) || v.equal?(false) } &&
           cursors.all? { |v| v.instance_of?(Integer) && v >= -1 }
      raise Refused, "malformed flags or cursor positions"
    end

    legacy = layout.old_regional_count
    current = layout.current_regional_count
    size = unlocked.length
    unless size == legacy + 1 || size == current + 1
      raise Refused, "unknown profile length"
    end
    # -1 is the National selection token, not an array index. Positive
    # selection IDs address regional entries only; old explicit 35 is invalid.
    unless selected.instance_of?(Integer) && selected >= -1 && selected < size - 1
      raise Refused, "invalid selected dex"
    end
    if size == current + 1
      return {status: :already_current, unlocked: unlocked.dup, cursors: cursors.dup, selected: selected}
    end

    {
      status: :planned,
      unlocked: unlocked.take(legacy) + [false, unlocked.fetch(legacy)],
      cursors: cursors.take(legacy) + [0, cursors.fetch(legacy)],
      selected: selected,
    }
  end
end
