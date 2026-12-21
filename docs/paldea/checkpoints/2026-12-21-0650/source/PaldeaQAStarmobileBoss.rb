# Five opponent-only Starmobiles. No new catchable species/forms or save flags.
module PaldeaQAStarmobileBoss
  EVENT=:paldea_qa_starmobile_owned_event
  ENEMY=:paldea_qa_starmobile_exact_enemy
  ACTIVE=:paldea_qa_starmobile_active
  OWNED_SOURCE="Data/blue-paldea-integrated-qa/MapIDStarSegin.rb".freeze
  OWNED_SHA="08720bd113847be0b4cd421fcb52dda20ecd5334fe5f1dfc011675195f621522".freeze
  STAT_IVARS=[:@totalhp, :@attack, :@defense, :@spatk, :@spdef, :@speed].freeze
  # [display name, original level, form, type, ability, original in-battle stats, moves, native coach ID]
  ROWS={
    segin:["Segin",20,5,:DARK,:INTIMIDATE,[160,36,47,35,38,129].freeze,
      [:WICKEDTORQUE,:SNARL,:METALSOUND,:SWIFT].freeze,:MAPID_STAR_GIACOMO].freeze,
    schedar:["Schedar",26,1,:FIRE,:SPEEDBOOST,[204,49,60,29,51,128].freeze,
      [:OVERHEAT,:BLAZINGTORQUE,:SCREECH,:SWIFT].freeze,:MAPID_STAR_MELA].freeze,
    navi:["Navi",32,4,:POISON,:TOXICDEBRIS,[252,60,80,50,70,130].freeze,
      [:SPINOUT,:NOXIOUSTORQUE,:FLAMECHARGE,:SMOG].freeze,:MAPID_STAR_ATTICUS].freeze,
    ruchbah:["Ruchbah",50,2,:FAIRY,:MISTYSURGE,[380,90,120,70,90,132].freeze,
      [:STEELROLLER,:MAGICALTORQUE,:CONFUSERAY,:SPINOUT].freeze,:MAPID_STAR_ORTEGA].freeze,
    caph:["Caph",56,3,:FIGHTING,:STAMINA,[408,95,120,80,85,131].freeze,
      [:COMBATTORQUE,:SPINOUT,:SHIFTGEAR,:HIGHHORSEPOWER].freeze,:MAPID_STAR_ERI].freeze
  }.freeze
  PINS={
    "Graphics/Pokemon/Starmobiles/[5,8]Paldea_Segin.png"=>"65935fd9959238cc433d422cb6d51ccca71d8e9ab5f0e1610318f648a2375718",
    "Graphics/Pokemon/Starmobiles/[5,8]Paldea_Schedar.png"=>"e7077ae61878c1d2a66853a06548fce9e33d8edbd37c6a5d66b88d105b7bee42",
    "Graphics/Pokemon/Starmobiles/[5,8]Paldea_Navi.png"=>"008ebcc23d9ccb2b817e7541d93b97ab7a9ebf8f20f6955a227a9d1ffaaa6a8a",
    "Graphics/Pokemon/Starmobiles/[5,8]Paldea_Ruchbah.png"=>"e42fa6377752c6674d4daacff640db934cdf727b5880690a3fa8a9acd7bcefd0",
    "Graphics/Pokemon/Starmobiles/[5,8]Paldea_Caph.png"=>"bb9a186e274d8be33149f408b94bad8fa89ffee793f84994517cbd8145745091"
  }.freeze

  def self.stats_for(original,ref,to)
    raise ArgumentError,"Starmobile levels" unless [ref,to].all?{|n|n.is_a?(Integer) && n.between?(1,100)}
    original.each_with_index.map do |value,index|
      old_offset=index.zero? ? ref+10 : 5
      new_offset=index.zero? ? to+10 : 5
      [1,new_offset+((value-old_offset)*to+ref/2)/ref].max
    end.freeze
  end

  def self.owned_event?(ctx)
    ctx && BlueKalosAndroidBoot.owned? && ctx[:map].equal?($game_map) && ctx[:player].equal?($game_player) &&
      PaldeaStarfall.owned?(:boss,ctx[:crew],ctx[:map],ctx[:event],ctx[:id],ctx[:player])
  end

  def self.model(pokemon)
    ctx=Thread.current[ACTIVE]
    return nil unless ctx && pokemon && ctx[:pokemon].equal?(pokemon) &&
      PaldeaStarfallBattles.native_active? && owned_event?(ctx[:source])
    ctx[:row]
  end

  module OwnedEvent
    def on_event(id,event,role,crew=nil)
      return super unless role==:boss && ROWS.key?(crew) && !Thread.current[EVENT] && $player && $player.party
      ctx={crew:crew,map:$game_map,player:$game_player,event:event,id:id}
      return super unless PaldeaQAStarmobileBoss.owned_event?(ctx)
      level=$player.party.reject{|p|!p || p.egg?}.map(&:level).max
      return super unless level && level.between?(1,100)
      begin
        # Snapshot the real team before any scoped QA-only opponent fixture adds party members.
        Thread.current[EVENT]=ctx.merge(level:level).freeze
        super
      ensure
        Thread.current[EVENT]=nil
      end
    end
  end

  module NativeRoster
    def native(tag,team)
      ctx=Thread.current[EVENT]
      return super unless ctx && ctx[:crew]==tag && PaldeaQAStarmobileBoss.owned_event?(ctx) &&
        team.equal?(PaldeaStarfallBattles::BASES[tag]) && !Thread.current[ENEMY]
      row=ROWS.fetch(tag)
      _label,old_level,form,type,ability,raw,moves,_coach=row
      existing=team.last
      unless existing && existing.values_at(0,1,2,4,5,6)==[:REVAVROOM,old_level,ability,nil,form,type]
        Paldea02.note("PALDEA_QA_STARMOBILE_ROSTER_REFUSED #{tag}")
        return nil
      end
      new_team=team.dup
      new_team[-1]=[:REVAVROOM,ctx[:level],ability,moves,nil,form,type].freeze
      record={source:ctx,row:row,old:team,new:new_team.freeze,
        stats:PaldeaQAStarmobileBoss.stats_for(raw,old_level,ctx[:level])}.freeze
      begin
        Thread.current[ENEMY]=record
        super(tag,record[:new])
      ensure
        Thread.current[ENEMY]=nil
      end
    end
  end

  module BattleEntrance
    def run(map_id,trainer,&fight)
      ctx=Thread.current[ENEMY]
      return super unless ctx && fight && PaldeaStarfallBattles.native_active? &&
        PaldeaQAStarmobileBoss.owned_event?(ctx[:source]) && map_id==ctx[:source][:map].map_id
      row=ctx[:row]
      party=trainer.party
      last=party.last
      template=ctx[:new].last
      unless trainer.trainer_type==row[7] && party.length==ctx[:new].length &&
        party[0...-1].zip(ctx[:old][0...-1]).all?{|pk,r|pk.species==r[0] && pk.level==r[1] && pk.form==r[5]} &&
        last && last.species==:REVAVROOM && last.form==template[5] && last.level==template[1] &&
        last.ability_id==template[2] && last.moves.map(&:id)==template[3] && last.types==[template[6]]
        Paldea02.note("PALDEA_QA_STARMOBILE_OPPONENT_REFUSED #{ctx[:source][:crew]}")
        return nil
      end
      super(map_id,trainer) do
        signed=PaldeaKofuExactDuel.scope
        next nil unless signed && signed[:opponent].equal?(trainer) && !Thread.current[ACTIVE]
        record={source:ctx[:source],pokemon:last,row:row}.freeze
        begin
          Thread.current[ACTIVE]=record
          last.nature=:SERIOUS
          last.item=nil
          last.name="#{row[0]} Starmobile"
          STAT_IVARS.zip(ctx[:stats]).each{|ivar,value|last.instance_variable_set(ivar,value)}
          last.hp=ctx[:stats][0]
          Paldea02.note("PALDEA_QA_STARMOBILE_ARMED #{ctx[:source][:crew]} lv=#{last.level} type=#{last.types.join} ability=#{last.ability_id} stats=#{ctx[:stats].join(',')} original_levels=#{party[0...-1].map(&:level).join(',')}")
          fight.call
        ensure
          Thread.current[ACTIVE]=nil
        end
      end
    end
  end

  module BattleSprites
    def sprite_bitmap_from_pokemon(pkmn,back=false,species=nil)
      row=back ? nil : PaldeaQAStarmobileBoss.model(pkmn)
      return super unless row
      path="Graphics/Pokemon/Starmobiles/[5,8]Paldea_#{row[0]}.png"
      sprite=AnimatedBitmap.new(path)
      unless sprite.length==5 && sprite.width==192 && sprite.height==134
        sprite.dispose
        raise "Starmobile frame layout"
      end
      Paldea02.note("PALDEA_QA_STARMOBILE_DRAWN #{row[0]} 192x134 frames=5")
      sprite
    end
  end

  module BattlerRules
    def pbCanInflictStatus?(*args,**kw)
      return false if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbCanConfuse?(*args,**kw)
      return false if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbCanAttract?(*args,**kw)
      return false if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbFlinch(*args,**kw)
      return if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def canChangeType?(*args,**kw)
      return false if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbChangeTypes(*args,**kw)
      return if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbReducePP(*args,**kw)
      return true if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
    def pbReducePPOther(*args,**kw)
      return if PaldeaQAStarmobileBoss.model(pokemon)
      super
    end
  end

  module TransformGuard
    def pbFailsAgainstTarget?(user,target,show_message)
      if target.respond_to?(:pokemon) && PaldeaQAStarmobileBoss.model(target.pokemon)
        @battle.pbDisplay(_INTL("But it failed!")) if show_message
        return true
      end
      super
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PaldeaAndroidDisposableProfile.verify!(OWNED_SOURCE,OWNED_SHA,crypto,150_000)
    PINS.each do |path,digest|
      bytes=PaldeaAndroidDisposableProfile.verify!(path,digest,crypto,4_000_000)
      raise "Starmobile file type" unless bytes.byteslice(0,8)=="\x89PNG\r\n\x1a\n".b
    end
    ROWS.each_value do |r|
      raise "Starmobile definition" unless GameData::Ability.exists?(r[4]) && GameData::Type.exists?(r[3]) &&
        GameData::Nature.exists?(:SERIOUS) && r[6].all?{|id| GameData::Move.exists?(id)} &&
        GameData::Species.get_species_form(:REVAVROOM,r[2]).form==r[2] && stats_for(r[5],r[1],r[1])==r[5]
    end
    PaldeaStarfall.singleton_class.prepend(OwnedEvent)
    PaldeaStarfallBattles.singleton_class.prepend(NativeRoster)
    PaldeaKofuExactDuel.singleton_class.prepend(BattleEntrance)
    GameData::Species.singleton_class.prepend(BattleSprites)
    Battle::Battler.prepend(BattlerRules)
    if defined?(Battle::Move::TransformUserIntoTarget)
      Battle::Move::TransformUserIntoTarget.prepend(TransformGuard)
    end
    Paldea02.note("PALDEA_QA_STARMOBILE_BOUND count=#{ROWS.length}")
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_QA_STARMOBILE_BIND_FAIL",e)
    false
  end
end
PaldeaQAStarmobileBoss.bind!
