# AP06g diagnostic only. Observe the native save caller and stop before any write.
# No production code or caller can activate this file; it is loaded in runner-local Main only.
module AlolaIkiSeamSaveBoundary
  class SaveAttempt < StandardError; end

  class Fence
    attr_reader :root
    def initialize(root)
      @root=File.realpath(root)
      raise "scratch save directory must start empty" unless Dir.empty?(@root)
      @dispatch=nil
    end
    def source(where)
      where.first(8).map { |l| [File.basename(l.path.tr("\\","/")),l.lineno,l.base_label] }
    end
    def auto_requested(where)
      raise SaveAttempt,"AP06g duplicate pending auto-save dispatch" if @dispatch
      @dispatch=source(where)
      begin
        yield
      ensure
        @dispatch=nil
      end
    end
    def block_write(api,where,slot,auto,path=nil)
      candidate=path.nil? ? nil : File.expand_path(path.to_s)
      context={
        api:api,slot:slot.to_s,auto:auto.equal?(true),file:candidate && File.basename(candidate),
        scoped:candidate && File.dirname(candidate).downcase==@root.downcase,
        auto_caller:@dispatch,caller:source(where),map:$game_map&.map_id,
        player:($game_player ? [$game_player.x,$game_player.y] : nil),
        native_ticks:($player.autosave_steps if $player&.respond_to?(:autosave_steps)),
        save_count:($game_system.save_count if $game_system&.respond_to?(:save_count)),
        scratch_entries:Dir.children(@root).sort
      }
      raise SaveAttempt,"AP06g refused native save before writing: #{context.inspect}"
    end
  end

  module GameSaveTrace
    def auto_save(*args,**opts,&blk)
      audit=AlolaIkiSeamSaveBoundary.active
      return super unless audit
      audit.auto_requested(caller_locations(1,8)) { super }
    end
    def save(*args,**opts,&blk)
      audit=AlolaIkiSeamSaveBoundary.active
      return super unless audit
      slot=args[0]
      path=slot && SaveData.respond_to?(:get_full_path,true) ? SaveData.send(:get_full_path,slot) : nil
      audit.block_write(:Game_save,caller_locations(1,8),slot,args[1],path)
    end
  end
  module SaveDataWriteTrace
    def save_to_file(path,*args,**opts,&blk)
      audit=AlolaIkiSeamSaveBoundary.active
      return super unless audit
      audit.block_write(:SaveData_save_to_file,caller_locations(1,8),nil,false,path)
    end
  end

  def self.active
    @active
  end
  def self.with(fence)
    raise "AP06g invalid nested save fence" if @active || !fence.instance_of?(Fence)
    @active=fence
    begin
      yield
    ensure
      @active=nil
    end
  end
  def self.install!
    raise "unexpected engine save contract" unless Game.respond_to?(:save) &&
      Game.respond_to?(:auto_save) && SaveData.respond_to?(:save_to_file,true)
    Game.singleton_class.prepend(GameSaveTrace) unless Game.singleton_class.ancestors.include?(GameSaveTrace)
    SaveData.singleton_class.prepend(SaveDataWriteTrace) unless SaveData.singleton_class.ancestors.include?(SaveDataWriteTrace)
  end
end
