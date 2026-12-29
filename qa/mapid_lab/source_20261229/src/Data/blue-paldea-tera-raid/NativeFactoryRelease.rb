# Native participant construction for the raid pilot. No writes to actual party or saves.
module BluePaldeaTeraRaid
  class NativeFactory
    class Unsupported < StandardError;end
    STATS=[:HP,:ATTACK,:DEFENSE,:SPEED,:SPECIAL_ATTACK,:SPECIAL_DEFENSE].freeze
    TYPES=[:NORMAL,:FIGHTING,:FLYING,:POISON,:GROUND,:ROCK,:BUG,:GHOST,:STEEL,:FIRE,:WATER,:GRASS,:ELECTRIC,:PSYCHIC,:ICE,:DRAGON,:DARK,:FAIRY].freeze
    def initialize(mapping:,roster:,boss_generator:nil,allow_visual_fallback:false)
      @mapping=mapping;@roster=roster;@boss_generator=boss_generator;@allow_visual_fallback=allow_visual_fallback
    end
    def normalize(s)
      s.to_s.downcase.gsub(/[^a-z0-9]/,"")
    end
    def unique_name(klass,expected)
      desired=normalize(expected);found=[]
      klass.each do |record|
        names=[:id,:name,:real_name].filter_map{|key|normalize(record.public_send(key)) if record.respond_to?(key)}
        found<<record if names.include?(desired)
      end
      raise Unsupported,"unverified native name #{expected}" unless found.size==1
      found.first.id
    end
    def mapped_species(row)
      source_id=Integer(row.fetch("species_id"));form=Integer(row.fetch("form"))
      raw=@mapping.species(source_id,form)
      base,native_form=raw.is_a?(Array) ? raw : [raw,0]
      record=GameData::Species.get_species_form(base,native_form)
      raise Unsupported,"native species/form unavailable #{source_id}/#{form}" unless record && record.species==base && record.form==native_form
      [base,native_form]
    end
    def mapped_move(id,expected=nil)
      symbol=begin
        @mapping.move(Integer(id))
      rescue BluePaldeaTeraRaid::MappingError
        raise unless expected
        unique_name(GameData::Move,expected)
      end
      raise Unsupported,"native move unavailable #{id}" unless GameData::Move.exists?(symbol)
      symbol
    end
    def mapped_type(id)
      raise Unsupported,"unresolved original NPC Tera type" if id.nil?
      symbol=TYPES.fetch(Integer(id))
      raise Unsupported,"native Tera type unavailable #{id}" unless GameData::Type.exists?(symbol)
      symbol
    end
    def stats!(pokemon,ivs,evs)
      raise Unsupported,"unexpected IV/EV vector" unless ivs.size==6 && evs.size==6
      STATS.each_with_index do |stat,i|
        pokemon.iv[stat]=Integer(ivs[i]);pokemon.ev[stat]=Integer(evs[i])
      end
    end
    def trainer_type(raw)
      desired=normalize(raw);found=[]
      GameData::TrainerType.each{|d|found<<d.id if normalize(d.id)==desired || (d.respond_to?(:real_name) && normalize(d.real_name)==desired)}
      return found.first if found.size==1
      raise Unsupported,"original NPC trainer class unavailable #{raw}" unless @allow_visual_fallback && GameData::TrainerType.exists?(:YOUNGSTER)
      :YOUNGSTER # explicitly pilot-only visual fallback; native combat stats unaffected
    end
    def npc(row)
      species,form=mapped_species(row)
      trainer=NPCTrainer.new(row.fetch("trainer_name"),trainer_type(row.fetch("trainer_type")))
      pokemon=Pokemon.new(species,Integer(row.fetch("level")),trainer,true,false)
      pokemon.form_simple=form
      pokemon.forced_form=form # ephemeral original raid partner, never saved
      pokemon.gender=Integer(row.fetch("gender"))
      pokemon.nature=:HARDY
      pokemon.shiny=false
      pokemon.poke_ball=:POKEBALL
      pokemon.item=nil
      stats!(pokemon,row.fetch("ivs"),row.fetch("evs"))
      ability_slot={1=>0,2=>1,4=>2}.fetch(Integer(row.fetch("ability_number")))
      pokemon.ability_index=ability_slot
      expected_ability=unique_name(GameData::Ability,row.fetch("ability_name"))
      raise Unsupported,"native ability differs #{row['trainer_id']}" unless pokemon.ability_id==expected_ability
      pokemon.moves.replace(row.fetch("move_ids").zip(row.fetch("move_names")).map{|id,name|Pokemon::Move.new(mapped_move(id,name))})
      # Two original partner records have no explicit Tera override. Solo NPCs
      # never activate Tera here; retain native default without inventing a type.
      native_tera=row.fetch("tera_type_id")
      pokemon.tera_type=mapped_type(native_tera) unless native_tera.nil?
      pokemon.calc_stats
      pokemon.hp=pokemon.totalhp
      actual_fields=[pokemon.species,pokemon.form_simple,pokemon.level,pokemon.gender,pokemon.ability_id,pokemon.moves.size]
      expected_fields=[species,form,Integer(row.fetch("level")),Integer(row.fetch("gender")),expected_ability,3]
      raise Unsupported,"native NPC attributes changed #{row['trainer_id']} actual=#{actual_fields.inspect} expected=#{expected_fields.inspect}" unless actual_fields==expected_fields
      {pokemon:pokemon,trainer:trainer,source:row}
    end
    def selected_host(player,selection)
      if selection.is_a?(Hash)
        origin=selection.fetch(:origin)
        host=selection.fetch(:pokemon)
        raise Unsupported,"invalid actual host" unless host.is_a?(Pokemon) && !host.egg?
        case origin
        when :party
          slot=Integer(selection.fetch(:party_index))
          raise Unsupported,"selected host not existing party slot" unless slot.between?(0,player.party.length-1) && player.party[slot].equal?(host)
        when :box
          box=Integer(selection.fetch(:box));slot=Integer(selection.fetch(:slot))
          raise Unsupported,"selected host not actual PC slot" unless box.between?(0,$PokemonStorage.maxBoxes-1) && slot.between?(0,$PokemonStorage.maxPokemon(box)-1) && $PokemonStorage[box,slot].equal?(host)
        else
          raise Unsupported,"unknown selection origin"
        end
        return [host,origin]
      end
      host=selection
      raise Unsupported,"raid host must be actual party member" unless host.is_a?(Pokemon) && !host.egg? && player.party.any?{|p|p.equal?(host)}
      [host,:party]
    end
    def participants(player:,host:,stage:,seed:)
      source,origin=selected_host(player,host)
      battle_host=source.clone
      raise Unsupported,"native host copy not distinct" if battle_host.equal?(source)
      battle_host.heal
      raise Unsupported,"raid host clone not fully healed" unless battle_host.hp==battle_host.totalhp && battle_host.status==:NONE && battle_host.moves.all?{|m|m.pp==m.total_pp}
      rows=@roster.draw(stage:stage,host_level:source.level,seed:seed)
      [{pokemon:battle_host,trainer:player,source_host:source,origin:origin}]+rows.map{|r|npc(r)}
    end
    def boss(profile:,seed:,mapped:)
      raise Unsupported,"verified individual generator required" unless @boss_generator
      @boss_generator.call(profile:profile,seed:seed,mapped:mapped)
    end
  end
end
