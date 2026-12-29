# True original raid-seed individual fields adapted into isolated native Pokemon.
# No direct capture storage, no reward, no save writes.
module BluePaldeaTeraRaid
  class NativeBossBuilder
    class Unsupported < StandardError;end
    STATS=[:HP,:ATTACK,:DEFENSE,:SPEED,:SPECIAL_ATTACK,:SPECIAL_DEFENSE].freeze
    STAT_ACCESS=[:totalhp,:attack,:defense,:speed,:spatk,:spdef].freeze
    TYPES=NativeFactory::TYPES
    def initialize(individual:)
      @individual=individual
    end
    def exact_name(klass,name)
      normalize=->(s){s.to_s.downcase.gsub(/[^a-z0-9]/,"")}
      matches=[]
      klass.each do |r|
        fields=[:real_name,:name,:id].filter_map{|k|normalize.call(r.public_send(k)) if r.respond_to?(k)}
        matches<<r.id if fields.include?(normalize.call(name))
      end
      raise Unsupported,"native identity ambiguous or missing #{name}" unless matches.size==1
      matches.first
    end
    def build(fields,mapped,owner:,ball:nil)
      raw=mapped.fetch(:species);species,form=raw.is_a?(Array) ? raw : [raw,0]
      # Native automatic seasonal/gender/time forms must not replace the source
      # individual while it is constructed outside battle. Use actual stored form.
      pk=Pokemon.new(species,Integer(fields.fetch("level")),owner,true,false)
      pk.form_simple=form
      pk.forced_form=form
      pk.personalID=Integer(fields.fetch("pid"))
      pk.gender=Integer(fields.fetch("gender"))
      pk.nature=exact_name(GameData::Nature,fields.fetch("nature_name"))
      pk.shiny=fields.fetch("shiny")
      pk.poke_ball=ball if ball
      pk.item=nil
      STATS.each_with_index do |stat,i|
        pk.iv[stat]=Integer(fields.fetch("ivs_by_stat").fetch(stat.to_s))
        pk.ev[stat]=Integer(fields.fetch("evs").fetch(i))
      end
      pk.ability_index=Integer(fields.fetch("ability_slot"))
      expected_ability=exact_name(GameData::Ability,fields.fetch("ability_name"))
      raise Unsupported,"native ability slot does not match source" unless pk.ability_id==expected_ability
      tera=TYPES.fetch(Integer(fields.fetch("tera_type_id")))
      raise Unsupported,"registry and seed differ on Tera type" unless tera==mapped.fetch(:tera_type) && GameData::Type.exists?(tera)
      pk.tera_type=tera
      moves=mapped.fetch(:moves)
      raw_ids=fields.fetch("move_ids");raw_pp=fields.fetch("move_pp")
      raise Unsupported,"source move/PP raw shape mismatch" unless raw_ids.size==4 && raw_pp.size==4
      pairs=raw_ids.zip(raw_pp)
      first_zero=pairs.index{|id,pp|id==0 && pp==0}
      raise Unsupported,"invalid source padded move slots" unless pairs.all?{|id,pp|(id>0 && pp>0)||(id==0 && pp==0)} && (!first_zero || pairs.drop(first_zero).all?{|id,pp|id==0 && pp==0})
      effective=pairs.reject{|id,pp|id==0 && pp==0}
      pp=effective.map(&:last)
      raise Unsupported,"effective move/PP shape mismatch" unless moves.size==pp.size && !moves.empty?
      pk.moves.replace(moves.zip(pp).map do |id,original_pp|
        m=Pokemon::Move.new(id)
        # Boss uses infinite PP in the native raid context; captured creatures
        # retain the game-native max PP and as much original starting PP as fits.
        # Preserve original source PP separately rather than edit global move data.
        m.pp=[original_pp,m.total_pp].min
        m
      end)
      pk.instance_variable_set(:@blue_raid_sv_encryption_constant,Integer(fields.fetch("encryption_constant")))
      pk.instance_variable_set(:@blue_raid_sv_source_move_pp,pp.dup)
      pk.calc_stats;pk.hp=pk.totalhp
      pk.forced_form=nil if ball # captured Pokemon resumes ordinary game form rules
      actual=STAT_ACCESS.map{|k|pk.public_send(k)}
      raise Unsupported,"native vs source stat mismatch #{actual.inspect} / #{fields['stats'].inspect}" unless actual==fields.fetch("stats")
      actual_fields=[pk.species,pk.form_simple,pk.level,pk.gender,pk.personalID,pk.shiny?]
      expected_fields=[species,form,Integer(fields.fetch("level")),Integer(fields.fetch("gender")),Integer(fields.fetch("pid")),fields.fetch("shiny")]
      raise Unsupported,"native boss field mutation actual=#{actual_fields.inspect} expected=#{expected_fields.inspect}" unless actual_fields==expected_fields
      pk
    end
    def battle(profile:,seed:,mapped:)
      fields=@individual.battle(profile,seed:seed)
      owner=Pokemon::Owner.new(Integer(fields.fetch("tid"))|(Integer(fields.fetch("sid"))<<16),"Tera Raid",2,0)
      build(fields,mapped,owner:owner)
    end
    def capture(profile:,seed:,mapped:,player:,ball:,defeated_source:)
      raise Unsupported,"missing defeated individual" unless defeated_source.is_a?(Pokemon)
      id=Integer(player.id)
      fields=@individual.capture(profile,seed:seed,tid:id&0xFFFF,sid:(id>>16)&0xFFFF)
      original=@individual.battle(profile,seed:seed)
      raise Unsupported,"defeated source not matching the raid individual" unless defeated_source.personalID==Integer(original.fetch("pid")) && defeated_source.level==Integer(original.fetch("level")) && defeated_source.shiny? ==original.fetch("shiny")
      pk=build(fields,mapped,owner:Pokemon::Owner.new_from_trainer(player),ball:ball)
      raise Unsupported,"capture owner mismatch" unless pk.owner.id==player.id
      pk
    end
  end
end
