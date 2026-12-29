# encoding: UTF-8
# Inactive direct native wild runner for ordinary legend encounter and KO.
# This file never grants Pokémon itself. It uses actual native decision and
# the caught individual identity; DBK scripted multi-raid must still be bound.
require_relative "MapIDGalarFinale"
module MapIDGalarFinale
  class NativeWildRunner
    class IdentityMismatch < StandardError;end
    def self.scope;@scope;end
    def self.scope=(x);@scope=x;end
    def initialize(catalog,role_maps:,nocapture_proc:nil,identity_guard_proc:nil)
      @catalog=catalog;@maps=role_maps;@nocapture=nocapture_proc || lambda {setBattleRule("nevercapture","nobag"); $game_temp.battle_rules["captureSuccess"]==false && $game_temp.battle_rules["noBag"]==true};@identity_guard=identity_guard_proc
    end
    def bind!
      raise "native wild API missing" unless defined?(WildBattle) && WildBattle.respond_to?(:start_core)
      raise "live identity guard must be certified" unless @identity_guard.respond_to?(:call)
      Battle.prepend(Witness) unless Battle.ancestors.include?(Witness)
      true
    end
    def build(spec)
      sp=spec["species"].to_sym;form=spec.fetch("form",0)
      sd=GameData::Species.get_species_form(sp,form)
      raise IdentityMismatch,"species/form unavailable #{sp}/#{form}" unless sd && sd.species==sp && sd.form==form
      pk=Pokemon.new(sd.species,spec["level"])
      pk.form_simple=form
      pk.forced_form=form if form>0 && MultipleForms.hasFunction?(sp,"getForm")
      raise IdentityMismatch,"species/form mismatch" unless pk.species==sp && pk.form_simple==form &&
        pk.species_data.id==sd.id && pk.species_data.types==sd.types
      pk.moves=spec["moves"].map{|m|raise "move missing #{m}" unless GameData::Move.exists?(m.to_sym);Pokemon::Move.new(m.to_sym)}
      if spec["item"]
        raise "item missing" unless GameData::Item.exists?(spec["item"].to_sym)
        pk.item=spec["item"].to_sym
      end
      pk.ability=spec["ability"].to_sym if spec["ability"] && pk.respond_to?(:ability=)
      pk.calc_stats;pk.heal
      pk
    end
    def call(key,role,data,token,host)
      d=data["wild"];id=data["id"]
      return nil unless d && %w[wild_ko wild_capture].include?(d["kind"]) &&
        host.region_key=="GALAR" && $game_map && @maps[role]==$game_map.map_id &&
        role==:summit && !$game_temp.in_battle && $player.able_pokemon_count>0 && !NativeWildRunner.scope
      return nil if d["capture"] && !host.capture_space?
      return nil if !d["capture"] && !@nocapture.respond_to?(:call)
      pk=build(d["pokemon"])
      identity="#{host.owner_id}:#{pk.personalID}"
      prior_partner=$PokemonGlobal.partner;prior_bgm=$PokemonGlobal.nextBattleBGM;prior_win=$PokemonGlobal.nextBattleVictoryBGM
      scope={token:token,map:$game_map.map_id,species:d["pokemon"]["species"],form:d["pokemon"].fetch("form",0),
        pid:pk.personalID,level:pk.level,capture:d["capture"],seen:false}
      NativeWildRunner.scope=scope
      $PokemonGlobal.partner=nil
      begin
        setBattleRule("single","nopartner","canLose","outcome",-1)
        setBattleRule("noDynamax","All")
        return nil if !d["capture"] && @nocapture.call!=true
        tracks=Array(@catalog["music"][id.start_with?("capture_") ? "hero_capture" : "eternatus"])
        music=(tracks+["SwSh 143 Battle! (Legendary Max Raid).ogg"]).find{|n|File.file?(File.join("Audio","BGM",n))}
        return nil unless music
        $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new(music.sub(/\.ogg\z/,""),100,100)
        # Guard proc must synchronously preserve exact identity through all existing
        # regional replacement hooks and return the actual native decision.
        victory=Dir.glob(File.join("Audio","BGM","SwSh 011 Victory!*")).find{|n|File.file?(n)}
        $PokemonGlobal.nextBattleVictoryBGM=RPG::AudioFile.new(File.basename(victory,".ogg"),100,100) if victory
        decision=@identity_guard.call(pk,scope){WildBattle.start_core(pk)}
        result=d["capture"] ? :capture : :win
        expected=d["capture"] ? 4 : 1
        return nil unless scope[:seen] && decision==expected
        if d["capture"]
          after=host.owned_snapshot
          return nil unless after && after[identity] && after[identity][:species]==scope[:species] &&
            after[identity][:form]==d["catch_form"]
        end
        {kind: :wild,action:key,role:role,owner:host.owner_id,token:token,native:true,result:result,
          decision:decision,encounter_key:id,species:scope[:species],opponent_form:scope[:form],
          captured_identity:d["capture"] ? identity : nil}
      rescue IdentityMismatch => e
        pbMessage("Encontro protegido indisponível. Nenhuma captura foi registrada.")
        nil
      ensure
        NativeWildRunner.scope=nil
        $PokemonGlobal.partner=prior_partner
        $PokemonGlobal.nextBattleBGM=prior_bgm
        $PokemonGlobal.nextBattleVictoryBGM=prior_win
        $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
      end
    end
    module Witness
      def pbStartBattle(*args,&block)
        s=NativeWildRunner.scope
        if s
          p=Array(@party2).first
          raise IdentityMismatch,"native replacement blocked" unless $game_map.map_id==s[:map] &&
            Array(@party2).length==1 && p && p.species.to_s==s[:species] &&
            p.form==s[:form] && p.personalID==s[:pid] && p.level==s[:level] && Array(@opponent).empty?
          s[:seen]=true
        end
        super
      end
    end
  end
end
