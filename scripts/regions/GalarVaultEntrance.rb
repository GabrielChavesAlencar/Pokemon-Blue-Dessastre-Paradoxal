# Guard the signed Vault door and same-owner first Raihan contact.
# PINS is populated only by an authenticated assembled QA cohort.
module BlueGalarVaultEntrance
  PINS={}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze
  IDS={raihan:[7005,7540],enter:[7005,7541],leave:[7034,7543]}.transform_values(&:freeze).freeze
  OPP={2=>8,4=>6,6=>4,8=>2}.freeze
  def self.prepare(revision:,rows:,map_hashes:,owner:,badge:,verify_map:,dialogue:,card_award:,bag:,isolated:)
    return nil unless !@active&&PINS.key?(revision)&&rows.is_a?(Hash)&&rows.keys.sort==IDS.keys.sort&&
      map_hashes.is_a?(Hash)&&map_hashes.keys.sort==[7005,7034]&&map_hashes.values.all?{|x|x.is_a?(String)&&x.match?(/\A[a-f0-9]{64}\z/)}&&
      [owner,badge,verify_map,dialogue,card_award,bag,isolated].all?{|x|x.is_a?(Proc)}&&isolated.call==true
    data=rows.to_h do |k,r|
      role,id=IDS.fetch(k)
      return nil unless r.is_a?(Hash)&&r.keys.sort==[:map,:id,:xy,:stand,:face,:landing].sort&&
        r.values_at(:map,:id)==[role,id]&&[r[:xy],r[:stand]].all?{|v|v.is_a?(Array)&&v.size==2&&v.all?{|n|n.is_a?(Integer)&&n>=0}}&&
        DIR.key?(r[:face])&&r[:stand].zip(DIR[r[:face]]).map{|a,b|a+b}==r[:xy]&&
        r[:landing].is_a?(Array)&&(k==:raihan ? r[:landing].empty? : r[:landing].size==4)
      [k,r.to_h{|key,val|[key,val.is_a?(Array) ? val.dup.freeze : val]}.freeze]
    end.freeze
    a,b=data.values_at(:enter,:leave)
    return nil unless a[:landing]==[7034,*b[:stand],OPP[b[:face]]]&&b[:landing]==[7005,*a[:stand],OPP[a[:face]]]
    digest=BlueGalarRailEngineEnvelope.sha256((["galar:hammerlocke:vault:v1",map_hashes[7005],map_hashes[7034]]+
      data.sort.map{|k,row|[k,row[:map],row[:id],*row[:xy],*row[:stand],row[:face],*row[:landing]].join(",")}).join("\n"))
    return nil unless digest==PINS[revision]
    Candidate.new(revision,data,map_hashes.transform_values{|h|h.dup.freeze}.freeze,
      owner,badge,verify_map,dialogue,card_award,bag,isolated)
  rescue StandardError
    nil
  end

  def self.publish!(c)
    return false if @active||!c.is_a?(Candidate)||c.bind! != true
    @active=c
    true
  end
  def self.active;@active;end

  class Candidate
    def initialize(rev,rows,hashes,owner,badge,map,dialogue,award,bag,isolated)
      @revision,@rows,@hashes,@owner,@badge,@map,@dialogue,@award,@bag,@isolated=rev,rows,hashes,owner,badge,map,dialogue,award,bag,isolated
    end
    def bind!
      verify_raihan=->(p,w){@raihan&&p.equal?(@raihan[0])&&identity==w&&contact?(:raihan,@raihan[1])==true}
      c=BlueGalarHammerlockeVaultCast.prepare(owner:@owner,badge:@badge,
        verify_vault:->(m){@map.call(m,7034,@hashes[7034])==true},verify_raihan:verify_raihan,
        dialogue:@dialogue,bag:@bag,armed:@isolated)
      return false unless c&&BlueGalarNativeActionTransit.configure!(scope: :hammerlocke_vault,cohort:@revision,
        verify:method(:verify).to_proc,accepted:method(:accepted).to_proc)&&
        (BlueGalarNativeActionTransit.installed?||BlueGalarNativeActionTransit.install! == true)&&
        BlueGalarHammerlockeVaultCast.publish!(c)==true
      @story=c.ledger
      true
    end
    def route6_ready?(meta)
      w=identity
      w&&w[0].equal?(meta)&&@story&&@story.allow_route6?
    end
    def raihan!(i)
      w=identity
      return false if @busy||!w||!@story||!contact?(:raihan,i)
      return true if @story.has_raihan_card?
      @busy=true
      begin
        return false unless @dialogue.call(:first_raihan,i)==true&&contact?(:raihan,i)&&identity==w&&
          @award.call(w,i)==true&&identity==w&&contact?(:raihan,i)
        proof={map:7005,owner:w[2],starter:w[3],complete:true}.freeze
        @raihan=[proof,i].freeze
        @story.finish!(:raihan,proof)==true
      ensure
        @raihan=nil
        @busy=false
      end
    end
    def authorize!(key,i)
      w=identity
      return false unless w&&@story&&[:enter,:leave].include?(key)&&@story.allow_vault?&&contact?(key,i)
      row=@rows[key]
      BlueGalarNativeActionTransit.arm(:hammerlocke_vault,{key:key,source:$game_map,target:row[:landing],
        identity:w,interpreter:i}.freeze)
    end

    private
    def identity
      w=@owner.call
      return nil unless @isolated.call==true&&$PokemonGlobal&&$player&&w.is_a?(Array)&&w.size==4&&
        w[0].equal?($PokemonGlobal)&&w[1].equal?($player)&&w[2]==$player.id&&w[3].is_a?(Integer)&&
        @badge.call(w)==true
      w.dup.freeze
    end
    def contact?(k,i)
      d=@rows[k];m=$game_map
      return false unless d&&m&&m.map_id==d[:map]&&@map.call(m,d[:map],@hashes[d[:map]])==true&&
        i&&$game_system&&i.equal?($game_system.map_interpreter)&&i.running?&&$game_player&&
        $game_temp&&!$game_temp.in_battle
      ev=i.get_self
      name=k==:raihan ? "GALAR_HAMMERLOCKE_RAIHAN_VAULT" : "GALAR_VAULT_"+k.to_s.upcase
      ev&&ev.id==d[:id]&&ev.map_id==d[:map]&&ev.trigger==0&&ev.name==name&&ev.equal?(m.events[ev.id])&&
        ev.list.equal?(i.instance_variable_get(:@list))&&[ev.x,ev.y]==d[:xy]&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*d[:stand],d[:face]]
    end
    def verify(phase,t,w)
      return false unless identity==w&&@story&&@story.allow_vault?
      case phase
      when :arm,:depart then contact?(t[:key],t[:interpreter])==true
      when :arrival
        map=t[:target][0]
        @map.call($game_map,map,@hashes[map])==true
      else false
      end
    end
    def accepted(cue)
      cue[:scope]==:hammerlocke_vault&&cue[:cohort]==@revision&&cue[:native_map].equal?($game_map)&&
        cue[:ticket]&&cue[:at]==cue[:ticket][:target]&&verify(:arrival,cue[:ticket],cue[:owner])==true
    end
  end
  private_constant :Candidate
end
