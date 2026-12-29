# Inactive candidate. Load only after core boot / bind and call activate! explicitly.
module MapIDGalarPendingStory
  STATE=:@blue_galar_pending_story_v1
  DATA=MapIDGalarPending25Teams::STORY
  ACTORS={7000=>[10871,"postwick_hop_initial",[45,18],"NPC_SWSH_Youngster"],7002=>[10872,"motostoke_west_hop",[5,13],"NPC_SWSH_Youngster"],7105=>[10873,"marnie_before_kabu",[13,16],"NPC_SWSH_Marnie"]}.freeze
  ALLY=[10874,"inn_yell_multi",[13,16],"NPC_SWSH_Youngster"].freeze
  def self.active?;@active==true;end
  def self.context?;active? && MapIDGalarFirstGym.context?;end
  def self.state
    return nil unless context? && $player && $PokemonGlobal
    s=$PokemonGlobal.instance_variable_get(STATE)
    if s.nil?
      s={owner:$player.id, wins:{}, legacy:{}}
      $PokemonGlobal.instance_variable_set(STATE,s)
    end
    return nil unless s.is_a?(Hash) && s[:owner]==$player.id && s[:wins].is_a?(Hash) && s[:legacy].is_a?(Hash)
    s
  end
  def self.achievements
    r=$PokemonGlobal.blue_regions
    r ? BlueRegions.local_achievements(r,"GALAR") : []
  end
  def self.g1;MapIDGalarFirstGym.flags;end
  def self.g3;MapIDGalarThirdGym.flags;end
  def self.legacy?(key)
    s=state; a=g1; b=g3
    return false unless s && a && b
    f=a[:flags];w=a[:wins];t=b[:flags];ach=achievements
    progressed=case key
      when "postwick_hop_initial" then f["weald"] || f["endorsement"] || f["ceremony"] || !(ach & %w[GRASS WATER FIRE FIGHTING GHOST FAIRY ROCK ICE DARK DRAGON CHAMPION]).empty?
      when "inn_yell_multi" then f["lodge"] || f["ceremony"] || !(ach & %w[GRASS WATER FIRE FIGHTING GHOST FAIRY ROCK ICE DARK DRAGON CHAMPION]).empty?
      when "motostoke_west_hop" then w["bede"] || ach.include?("GRASS") || ach.include?("WATER") || ach.include?("FIRE")
      when "marnie_before_kabu" then t["rested"] || ach.include?("FIRE")
      end
    s[:legacy][key]=true if progressed && !s[:wins][key]
    s[:legacy][key]==true
  end
  def self.done?(k)
    s=state;s && (s[:wins][k]==true || legacy?(k))
  end
  def self.eligible?(k)
    return false unless state && MapIDGalarFirstGym.starter? && !done?(k)
    a=g1;return false unless a
    case k
    when "postwick_hop_initial" then true
    when "inn_yell_multi" then a[:wins]["yell1"] && a[:wins]["yell2"]
    when "motostoke_west_hop" then a[:flags]["ceremony"]
    when "marnie_before_kabu" then MapIDGalarThirdGym.water? && MapIDGalarThirdGym.allowed?("mine_done")
    else false
    end
  end
  def self.sprite_for(row);row[3];end
  def self.register_rows!(rows,base)
    done=[]
    begin
      rows.each_with_index do |row,i|
        uid,type,name,starter,party=row
        k=[type.to_sym,name,base+i]
        raise "trainer id conflict #{uid}" if GameData::Trainer::DATA.key?(k)
        raise "trainer type #{type}" unless GameData::TrainerType.exists?(type.to_sym)
        members=party.map do |sp,lv,moves,item|
          d=GameData::Species.get(sp.to_sym)
          raise "moves #{uid}" unless moves.all?{|m|GameData::Move.exists?(m.to_sym)}
          raise "item #{uid}" if item && !GameData::Item.exists?(item.to_sym)
          {species:d.species,form:d.form,level:lv,moves:moves.map(&:to_sym),item:item && item.to_sym}
        end
        GameData::Trainer.register(id:k,trainer_type:type.to_sym,real_name:name,version:base+i,pokemon:members)
        done<<k
      end
      rows.zip(done).to_h{|row,k|[row[0],k]}
    rescue Exception
      done.each{|k|GameData::Trainer::DATA.delete(k)}
      raise
    end
  end
  def self.foe(row,ids)
    key=ids.fetch(row[0])
    t=GameData::Trainer.get(*key).to_trainer
    lv=BlueCampaign.wild_level($player.party)
    raise "no scaled level" unless lv && lv>0
    row[4].each_with_index do |(sp,_,moves,item),i|
      p=t.party.fetch(i);d=GameData::Species.get(sp.to_sym)
      p.form=d.form if d.form!=0 && p.form!=d.form
      raise "species mismatch #{sp}" unless p.species_data.id==d.id
      p.level=lv;p.moves=moves.map{|m|Pokemon::Move.new(m.to_sym)}
      p.calc_stats;p.heal
    end
    t.instance_variable_set(:@mapid_galar_pending25_uid,row[0])
    t
  end
  def self.select(k)
    starter=$PokemonGlobal.instance_variable_get(MapIDNativeRegions::G_STATE)[:starter][:species].to_s
    DATA.fetch(k).find{|r|r[3]==starter} || DATA.fetch(k).find{|r|r[3].nil?}
  end
  def self.inject(map,id)
    return unless context? && !map.instance_variable_get(:@blue_lab_terrain_probe)
    row=ACTORS[id]
    row=ALLY if id==7105 && eligible?("inn_yell_multi")
    return unless row && eligible?(row[1])
    eid,key,xy,sprite=row
    MapIDGalarFirstGym.event(map,id,eid,xy,"Galar Pending Story #{key}","MapIDGalarPendingStory.interact(self)",sprite,0)
  end
  def self.remove_current_actor(k)
    return unless $game_map
    rows=ACTORS.values+[ALLY]
    rows.select{|r|r[1]==k}.each do |eid,key,xy,_|
      e=$game_map.events[eid]
      e.erase if e && e.name=="Galar Pending Story #{key}" && [e.x,e.y]==xy
    end
  end
  def self.interact(i)
    return false unless context? && $game_map && $game_player && $game_temp && !$game_temp.in_battle
    id=$game_map.map_id; row=([ACTORS[id]]+(id==7105 ? [ALLY] : [])).compact.find{|r|r[0]==i.instance_variable_get(:@event_id)}
    return false unless row && MapIDGalarFirstGym.contact(i,id,row[0],row[2],"Galar Pending Story #{row[1]}")
    fight(row[1])
  end
  def self.guard_contact?(i,id,eid,xy,name)
    $game_map && $game_map.map_id==id && i.instance_variable_get(:@event_id)==eid &&
      MapIDGalarFirstGym.contact(i,id,eid,xy,name)
  end
  def self.fight(k)
    s=state;return false unless eligible?(k) && s && $player.able_pokemon_count>0 && !$game_temp.in_battle && !@busy
    expected={"postwick_hop_initial"=>7000,"inn_yell_multi"=>7105,"motostoke_west_hop"=>7002,"marnie_before_kabu"=>7105}[k]
    return false unless $game_map && expected==$game_map.map_id
    row=select(k);return false unless row
    prior=$PokemonGlobal.partner
    @busy=true;@battle_map=$game_map.map_id
    begin
      if k=="inn_yell_multi"
        MapIDGalarThirdGym.set_partner(foe(row,@ids))
        foes=DATA.fetch(k).select{|r|r[3].nil?}.map{|r|foe(r,@ids)}
        raise "multi count" unless foes.size==2
        setBattleRule("double","canLose","outcome",-1)
        $PokemonGlobal.nextBattleBGM=RPG::AudioFile.new("SwSh 041 Battle! (Team Yell)",100,100)
        result=scoped_start(*foes)
      else
        setBattleRule("single","nopartner","canLose","outcome",-1)
        result=scoped_start(foe(row,@ids))
      end
      return false unless result==1 && state.equal?(s)
      s[:wins][k]=true
      remove_current_actor(k)
      pbMessage("Muito bem! Continue sua jornada.")
      true
    ensure
      $PokemonGlobal.partner=prior;$game_temp.clear_battle_rules
      @battle_map=nil;@busy=false
    end
  end
  def self.scoped_start(*foes)
    raise "pending battle already active" if @native_scope
    raise "unsigned pending foes" unless foes.all?{|t|t.instance_variable_get(:@mapid_galar_pending25_uid)}
    @native_scope={map:$game_map.map_id,foes:foes,token:Object.new}
    TrainerBattle.start_core(*foes)
  ensure
    @native_scope=nil
  end
  def self.owns_trainer?(trainer)
    s=@native_scope
    return false unless s && context? && $game_map && s[:map]==$game_map.map_id && trainer
    key=trainer.instance_variable_get(:@mapid_galar_pending25_uid)
    key && s[:foes].any?{|t|t.instance_variable_get(:@mapid_galar_pending25_uid)==key && t.name==trainer.name && t.trainer_type==trainer.trainer_type}
  end
  def self.owns_all?(trainers)
    ts=Array(trainers);!ts.empty? && ts.all?{|t|owns_trainer?(t)}
  end
  module ScopedCampaign
    def boss?(trainer);return true if MapIDGalarPendingStory.owns_trainer?(trainer);super;end
    def trainer_level(trainer,party=$player.party);return wild_level(party) if MapIDGalarPendingStory.owns_trainer?(trainer);super;end
    def expand_master_teams(trainers,level);return trainers if MapIDGalarPendingStory.owns_all?(trainers);super;end
  end
  module ScopedStory
    def regional_first_boss?(trainers);return true if MapIDGalarPendingStory.owns_all?(trainers);super;end
  end
  module ScopedMoves
    def apply(battle);return true if MapIDGalarPendingStory.owns_all?(battle.instance_variable_get(:@opponent));super;end
  end
  def self.scoped_loss?
    @busy && $game_map && $game_map.map_id==@battle_map && [7000,7002,7105].include?(@battle_map)
  end
  module Blackout
    def prepare(battle)
      return if MapIDGalarPendingStory.scoped_loss?
      super
    end
  end
  module Engine
    def setup(id,*args,&block)
      r=super
      MapIDGalarPendingStory.inject(self,id)
      r
    end
  end
  module FirstHooks
    def interact(i)
      m=MapIDGalarPendingStory
      if m.context?
        if m.guard_contact?(i,7022,9700,[44,65],"Galar First Gym weald") && !m.done?("postwick_hop_initial") && starter?
          return pbMessage("Leon: Antes de seguirmos, desafie Hop em Postwick.")
        elsif m.guard_contact?(i,7105,9710,[13,5],"Galar First Gym lodge") && m.eligible?("inn_yell_multi")
          return pbMessage("Recepcao: Hop aguarda a segunda batalha contra a Equipe Yell.")
        elsif m.eligible?("inn_yell_multi") && [[9708,[12,14],"yell1"],[9709,[15,14],"yell2"]].any?{|eid,xy,k|m.guard_contact?(i,7105,eid,xy,"Galar First Gym #{k}")}
          return m.fight("inn_yell_multi")
        end
      end
      result=super
      if m.context? && $game_map && $game_map.map_id==7105
        m.inject($game_map,7105)
      end
      result
    end
    def cross(i)
      m=MapIDGalarPendingStory
      if m.context? && m.guard_contact?(i,7002,9629,[0,13],"Galar First Gym portal 9629") &&
          [$game_player.x,$game_player.y,$game_player.direction]==[1,13,4] &&
          m.eligible?("motostoke_west_hop")
        return pbMessage("Hop: Vamos batalhar antes de seguir para a Rota 3!")
      end
      super
    end
  end
  module ThirdHooks
    def interact(i)
      m=MapIDGalarPendingStory
      if m.context? && m.guard_contact?(i,7105,9960,[13,5],"Galar Third Gym rest") &&
          m.eligible?("marnie_before_kabu")
        return pbMessage("Recepcao: Marnie quer batalhar antes do descanso.")
      end
      super
    end
  end
  def self.activate!
    return true if active?
    raise "prerequisite" unless MapIDGalarFirstGym.ready? && MapIDGalarThirdGym.ready?
    (ACTORS.values+[ALLY]).each{|r|raise "sprite #{r[3]}" unless File.file?("Graphics/Characters/#{r[3]}.png")}
    @ids=register_rows!(DATA.values.flatten(1),120)
    BlueCampaign.singleton_class.prepend(ScopedCampaign)
    BlueStory.singleton_class.prepend(ScopedStory)
    BlueTrainerMoves.singleton_class.prepend(ScopedMoves)
    Game_Map.prepend(Engine)
    MapIDGalarFirstGym.singleton_class.prepend(FirstHooks)
    MapIDGalarThirdGym.singleton_class.prepend(ThirdHooks)
    PaldeaBlackoutTravelQA.singleton_class.prepend(Blackout) if defined?(PaldeaBlackoutTravelQA)
    @active=true
  end
end



