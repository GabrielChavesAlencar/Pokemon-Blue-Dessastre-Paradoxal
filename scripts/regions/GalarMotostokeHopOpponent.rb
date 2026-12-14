# Official post-ceremony Hop party. The exact western Motostoke event
# supplies the authenticated contact; being the Budew ally never grants this.
module BlueGalarMotostokeHopOpponent
  TYPE=:BLUE_GALAR_MOTOSTOKE_R03_HOP
  STORE=:@blue_galar_r03_hop_win_v1
  EVENT_ID=7344
  MAP_ID=7002
  TEAMS=[:SOBBLE,:GROOKEY,:SCORBUNNY].map{|sp|[[:WOOLOO,11].freeze,[:ROOKIDEE,12].freeze,[sp,14].freeze].freeze}.freeze
  def self.bind(verify_contact:,starter:,isolated:)
    return nil unless [verify_contact,starter,isolated].all?{|f|f.is_a?(Proc)}&&isolated.call==true&&!@binding
    @binding=Opponent.new(verify_contact,starter,isolated)
    @binding.method(:battle).to_proc
  end
  def self.authored_opponents?(foes); @binding&&@binding.authored?(Array(foes)); end
  def self.authored_payout?(foe); authored_opponents?([foe]); end
  class Opponent
    def initialize(contact,starter,isolated)
      @contact,@starter,@isolated=contact,starter,isolated
    end
    def authored?(foes)
      !!(@match&&foes.size==1&&foes[0].equal?(@match[:foe])&&same?(@match[:owner],@match[:interpreter],@match[:version]))
    end
    def battle(type,name,version,requested,player,i)
      return nil if @match||type!=TYPE||name!="Hop"||!version.is_a?(Integer)||!version.between?(0,2)||
        requested!=TEAMS[version]||!player||!player.equal?($player)||!$PokemonGlobal
      starter=@starter.call($PokemonGlobal)
      return nil unless starter.is_a?(Hash)
      owner=[$PokemonGlobal,player,player.id,starter[:personal_id]].freeze
      return nil unless same?(owner,i,version)&&$game_temp&&!$game_temp.in_battle&&
        !$game_temp.waiting_trainer&&$game_temp.battle_rules.empty?&&owner[0].partner.nil?&&player.party.any?(&:able?)
      proof=[1,owner[2],owner[3],version].freeze
      if owner[0].instance_variable_defined?(STORE)
        return owner[0].instance_variable_get(STORE)==proof ? result(player,version) : nil
      end
      type_data=GameData::TrainerType.try_get(TYPE)
      data=GameData::Trainer.try_get(TYPE,"Hop",version)
      return nil unless type_data&&type_data.base_money==80&&data&&data.items.empty?&&data.pokemon.length==3
      foe=data.to_trainer
      return nil unless foe.trainer_type==TYPE&&foe.items.empty?&&foe.party.map{|m|[m.species,m.level]}==requested
      return nil unless pbConfirmMessage("Hop: Bora ver quanto a gente cresceu desde a última batalha?")
      return nil unless same?(owner,i,version)
      frame={owner:owner,interpreter:i,foe:foe,version:version,starts:0,decisions:[]}
      @match=frame
      EventHandlers.add(:on_start_battle,:blue_galar_signed_r03_hop,proc{
        frame[:starts]+=1 if @match.equal?(frame)&&same?(owner,i,version)
      })
      EventHandlers.add(:on_end_battle,:blue_galar_signed_r03_hop,proc{|decision,can_lose,*|
        frame[:decisions]<<decision if @match.equal?(frame)&&can_lose==true&&same?(owner,i,version)
      })
      setBattleRule("single","canLose","cannotRun","setStyle","outcomeVar",0)
      finished=TrainerBattle.start(foe)
      return nil unless finished==true&&frame[:starts]==1&&frame[:decisions]==[1]&&same?(owner,i,version)
      owner[0].instance_variable_set(STORE,proof)
      result(player,version)
    ensure
      if frame&&@match.equal?(frame)
        EventHandlers.remove(:on_start_battle,:blue_galar_signed_r03_hop)
        EventHandlers.remove(:on_end_battle,:blue_galar_signed_r03_hop)
        $game_temp.clear_battle_rules if $game_temp
        @match=nil
      end
    end
    private
    def same?(owner,i,v)
      return false unless @isolated.call==true&&owner[0].equal?($PokemonGlobal)&&owner[1].equal?($player)&&
        owner[2]==$player.id&&owner[3].is_a?(Integer)&&$game_map&&$game_map.map_id==MAP_ID&&
        i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?
      s=@starter.call(owner[0])
      return false unless s.is_a?(Hash)&&s[:owner_id]==owner[2]&&s[:personal_id]==owner[3]&&
        s[:species]==[:GROOKEY,:SCORBUNNY,:SOBBLE][v]
      e=i.get_self
      e&&e.id==EVENT_ID&&e.trigger==0&&e.name=="GALAR_CEREMONY_R03_HOP"&&
        $game_map.events[EVENT_ID].equal?(e)&&e.list.equal?(i.instance_variable_get(:@list))&&@contact.call($game_map,i)==true
    end
    def result(player,i)
      {result:1,role: :opponent_not_ally,team:TEAMS.fetch(i),player:player}.freeze
    end
  end
  private_constant :Opponent
end
