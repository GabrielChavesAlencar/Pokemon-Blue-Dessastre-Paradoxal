# Native Action witness for the two provisional Recon pairs, not a story event.
module AlolaReconContactQA
  CASES = [%w[Dulse Zossie].freeze,%w[Soliera Phyco].freeze].freeze
  ENTRY = [6037,25,1].freeze
  STANDS = {990=>[6037,11,16].freeze,991=>[6037,12,16].freeze}.freeze
  MARK = "ALOLA_AL01BC_NATIVE_RECON_CONTACT_OK"
  DIR = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.need(ok,text)
    AlolaRoute03MeadowNative.need(ok,"Recon: #{text}")
  end

  def self.watch(witness, event)
    need(@witness.nil? && @watched.nil?,"nested actor observation")
    @witness,@watched=witness,event
    begin
      yield
    ensure
      @witness=@watched=nil
    end
  end

  def self.heard(id,name)
    event=@watched
    need(@witness && event && event.id==id && event.name==name &&
      $game_map.map_id==6037 && $game_map.events[id].equal?(event) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(event) &&
      @witness.position==STANDS.fetch(id) && $game_player.direction==8,
      "native interpreter accepted a foreign actor")
    @witness.recon_heard(id,name)
  end

  module Witness
    def action(from,to,*rest)
      super
      recon_contact_roundtrip if from[0]==6036 && to==ENTRY
    end

    def recon_walk(label)
      rows=File.readlines("Data/blue-alola-fork-cave-#{label}.csv",chomp:true)
      AlolaReconContactQA.need(rows.length==29,"wrong cave leg")
      rows.each do |row|
        fields=row.split(",").map { |n| Integer(n,10) }
        d,x,y=fields
        dx,dy=DIR.fetch(d)
        mid,cx,cy=position
        AlolaReconContactQA.need(fields.length==3 && mid==6037 &&
          [cx+dx,cy+dy]==[x,y],"cave leg is not local")
        walk(d,[6037,x,y])
        @recon_moves+=1
      end
    end

    def recon_heard(id,name)
      @heard << [id,name]
    end

    def recon_press(event)
      at=STANDS.fetch(event.id)
      AlolaReconContactQA.need(position==at && still? && $game_map.events[event.id].equal?(event) &&
        !$game_player.passable?(at[1],at[2],8),"Recon actor did not occupy its collision tile")
      $game_player.turn_up
      AlolaReconContactQA.watch(self,event) do
        AlolaReconContactQA.need($game_player.check_event_trigger_there([0]) &&
          event.starting,"engine did not start the expected actor")
        settle(at)
      end
    end

    def recon_contact_roundtrip
      owner=$game_map
      AlolaReconContactQA.need(position==ENTRY && still? && owner.events.keys==[901] &&
        @recon_moves.nil?,"unexpected cave entry")
      @heard=[]
      @recon_moves=0
      turns=0
      recon_walk("out")
      CASES.each do |challenger,companion|
        live=[]
        begin
          [challenger,companion].zip([990,991]).each do |name,id|
            stand=STANDS.fetch(id)
            event=RPG::Event.new(stand[1],stand[2]-1)
            event.id=id
            event.name=name
            page=event.pages.fetch(0)
            page.graphic.character_name="AlolaNeutralReconQA"
            page.trigger=0
            page.through=false
            page.list=[RPG::EventCommand.new(355,0,["AlolaReconContactQA.heard(#{id},#{name.inspect})"]),
                       RPG::EventCommand.new(0,0,[])]
            AlolaReconContactQA.need(!owner.events.key?(id),"event slot already occupied")
            running=Game_Event.new(6037,event,owner)
            owner.events[id]=running
            live << running
          end
          $game_player.turn_down
          AlolaReconContactQA.need(!$game_player.check_event_trigger_there([0]),
            "wrong facing started the challenger")
          settle(STANDS.fetch(990))
          turns+=1
          walk(6,STANDS.fetch(991))
          recon_press(live.fetch(1))
          walk(4,STANDS.fetch(990))
          recon_press(live.fetch(0))
        ensure
          live.each do |event|
            AlolaReconContactQA.need(owner.events[event.id].equal?(event),"actor owner changed")
            owner.events.delete(event.id)
          end
        end
      end
      recon_walk("back")
      exact=CASES.flat_map { |a,b| [[991,b],[990,a]] }
      AlolaReconContactQA.need(position==ENTRY && owner.events.keys==[901] &&
        @heard==exact && turns==2 && @recon_moves==58,"wrong contact, movement or actor cleanup")
      File.binwrite("Data/blue-alola-recon-contact-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,*CASES.flatten,@recon_moves,@heard.length,turns,0].join(","))
    end
  end
end

AlolaRoute03MeadowNative::Witness.prepend(AlolaReconContactQA::Witness)
