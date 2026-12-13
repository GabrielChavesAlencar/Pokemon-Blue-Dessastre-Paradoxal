# Bind the approved Motostoke ceremony to the shared stock transfer witness.
# Inert until the regional assembler passes exact room and gameplay adapters.
module BlueGalarCeremonyTransitBinding
  def self.mount!(cohort:,pins:,verify_map:,starter:,registration:,hotel_rest:,ceremony:)
    return false if @mounted || !cohort.is_a?(String) || !cohort.match?(/\A[a-f0-9]{64}\z/) ||
      !pins.is_a?(Hash) || pins.keys.sort!=[:motostoke_arena,:motostoke_lobby] ||
      pins.values.any?{|v|!v.is_a?(String)||!v.match?(/\A[a-f0-9]{64}\z/)} ||
      ![verify_map,starter,registration,hotel_rest,ceremony].all?{|fn|fn.is_a?(Proc)} ||
      !defined?(BlueGalarNativeActionTransit) || !defined?(BlueGalarMotostokeArenaGate) ||
      !defined?(Scene_Map) || !defined?(EventHandlers)
    binding=Binding.new(pins,verify_map,starter,registration)
    observer=config_callback(binding)
    ok=BlueGalarNativeActionTransit.configure!(scope: :ceremony,cohort:cohort,
      verify:binding.method(:verify).to_proc,accepted:binding.method(:arrived).to_proc)
    return false unless ok
    BlueGalarMotostokeArenaGate.configure!(pins:pins,map_attestation:verify_map,starter:starter,
      registration:registration,hotel_rest:hotel_rest,ceremony:ceremony,native_observer:observer)
    BlueGalarNativeActionTransit.install!
    @mounted=binding
    true
  end

  def self.config_callback(binding)
    proc{|tag,payload|
      case tag
      when :arm
        BlueGalarNativeActionTransit.arm(:ceremony,payload)
      when :verified_arena_entry
        binding.visible_entry?(payload)
      else
        tag.is_a?(Hash) && binding.accept_frame?(tag,payload)
      end
    }
  end
  private_class_method :config_callback

  class Binding
    def initialize(pins,map,starter,registration)
      @pins=pins.transform_values{|x|x.dup.freeze}.freeze
      @map,@starter,@registration=map,starter,registration
    end

    def verify(step,ticket,who)
      return false unless who.is_a?(Array) && who.size==4 && who[0].equal?($PokemonGlobal) &&
        who[1].equal?($player) && current_key==who[2,2]
      source=ticket[:source]
      role=case step
      when :arm,:depart
        return false unless $game_map.equal?(source)
        ticket[:key]==:lobby_arena ? :motostoke_lobby : :motostoke_arena
      when :arrival
        return false if $game_map.equal?(source)
        ticket[:role]
      end
      role && @map.call($game_map,role,@pins.fetch(role))==true
    end

    def arrived(cue)
      ticket=cue[:ticket]
      return false if @frame || cue[:scope]!=:ceremony || !ticket
      @frame=cue
      ok=BlueGalarMotostokeArenaGate.consume!(ticket,$game_map,$game_player,cue)
      return false unless ok
      @entry=ticket[:key]==:lobby_arena ? cue : nil
      true
    ensure
      @frame=nil if cue && @frame.equal?(cue)
    end

    def accept_frame?(ticket,cue)
      @frame && @frame.equal?(cue) && cue[:ticket].equal?(ticket) && cue[:native_map].equal?($game_map)
    end

    def visible_entry?(who)
      row=@entry
      row && row[:native_map].equal?($game_map) && row[:role]==7103 &&
        row[:owner][0].equal?(who[0]) && row[:owner][1].equal?(who[1]) &&
        row[:owner][2,2]==who[2,2] && current_key==who[2,2]
    end

    private
    def current_key
      raw=@starter.call($PokemonGlobal)
      jersey=@registration.call($PokemonGlobal)
      return nil unless raw.is_a?(Hash) && $player && raw[:owner_id]==$player.id &&
        raw[:personal_id].is_a?(Integer) && jersey.is_a?(String)
      [raw[:personal_id],jersey]
    end
  end
  private_constant :Binding
end
