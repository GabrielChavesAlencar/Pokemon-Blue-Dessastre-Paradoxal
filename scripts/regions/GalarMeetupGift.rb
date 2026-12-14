# Sonia's one-off Meetup Spot gift. Uses the stock Box Link item; it
# neither adds a new item ID nor enables box use where stock forbids it.
module BlueGalarMeetupGift
  PINS={}.freeze
  STORE=:@blue_galar_meetup_box_link_v1
  KEY=:POKEMONBOXLINK
  MID=7038
  ID=7330
  NAME="GALAR_MEETUP_SONIA_BOX_LINK".freeze
  SPRITE="trainer_BLUE_GALAR_SONIA_QA".freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.bind!(revision:,contact:,attest:,starter:,rail_arrived:,isolated:)
    return nil if @gift||!PINS.key?(revision)||!revision.is_a?(String)||!revision.match?(/\A[0-9a-f]{64}\z/)||
      !contact.is_a?(Hash)||contact.keys.sort!=[:action,:stand,:face,:sha256].sort||
      ![attest,starter,rail_arrived,isolated].all?{|f|f.is_a?(Proc)}||isolated.call!=true||
      !defined?(GameData::Item)||!GameData::Item.exists?(KEY)
    action,stand,face,sha=contact.values_at(:action,:stand,:face,:sha256)
    return nil unless [action,stand].all?{|p|p.is_a?(Array)&&p.size==2&&p.all?{|i|i.is_a?(Integer)&&i>=0}}&&
      DIR.key?(face)&&stand.zip(DIR[face]).map{|a,b|a+b}==action&&sha.is_a?(String)&&sha.match?(/\A[0-9a-f]{64}\z/)
    seal=BlueGalarRailEngineEnvelope.sha256("galar:meetup-sonia:v1\n"+
      [MID,ID,NAME,SPRITE,*action,*stand,face,sha].join(","))
    return nil unless PINS[revision]==seal
    @gift=Gift.new(action.dup.freeze,stand.dup.freeze,face,sha.dup.freeze,attest,starter,rail_arrived,isolated)
  end
  def self.active;@gift;end

  class Gift
    def initialize(action,stand,face,sha,map,starter,rail,isolated)
      @action,@stand,@face,@sha,@map,@starter,@rail,@isolated=action,stand,face,sha,map,starter,rail,isolated
    end
    def seen?(meta)
      who=owner
      who&&who[0].equal?(meta)&&who[0].instance_variable_get(STORE)==stamp(who)
    end
    def talk!(i)
      who=owner
      return :closed if @busy||!who||!contact?(i)
      return :already_done if who[0].instance_variable_get(STORE)==stamp(who)
      return :closed if who[0].instance_variable_defined?(STORE)
      @busy=true
      begin
        bag=who[2]
        n=bag.quantity(KEY)
        pbMessage("Sonia: Você pode acessar suas Caixas em vários lugares com este aparelho.".dup)
        return :closed unless owner==who&&contact?(i)&&bag.quantity(KEY)==n
        if n.zero?
          added=bag.add(KEY,1)
          return :retry if !added&&bag.quantity(KEY)==0
          raise "unexpected Box Link stock mutation" unless added&&bag.quantity(KEY)==1
        end
        who[0].instance_variable_set(STORE,stamp(who))
        n.zero? ? :new_link : :kept_existing
      ensure
        @busy=false
      end
    end

    private
    def owner
      return nil unless @isolated.call==true&&$PokemonGlobal&&$player&&$bag&&
        defined?(BlueRegions)&&BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
      r=@starter.call($PokemonGlobal)
      return nil unless r.is_a?(Hash)&&r[:owner_id]==$player.id&&r[:personal_id].is_a?(Integer)&&
        @rail.call($PokemonGlobal)==true
      [$PokemonGlobal,$player,$bag,r[:owner_id],r[:personal_id]].freeze
    end
    def stamp(who);[1,who[3],who[4]].freeze;end
    def contact?(i)
      return false unless $game_map&&$game_player&&$game_map.map_id==MID&&$game_system&&i&&
        i.equal?($game_system.map_interpreter)&&i.running?&&$game_temp&&!$game_temp.player_transferring&&
        !$game_temp.in_battle&&@map.call($game_map,MID,@sha)==true
      e=i.get_self
      e&&e.equal?($game_map.events[ID])&&[e.id,e.map_id,e.name,e.character_name,e.trigger]==[ID,MID,NAME,SPRITE,0]&&
        e.list.equal?(i.instance_variable_get(:@list))&&[e.x,e.y]==@action&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*@stand,@face]
    end
  end
  private_constant :Gift
end
