# frozen_string_literal: true
require_relative "alola_primary_v01_lush_petals"
require_relative "alola_primary_v01_wela_summit"
module BlueAlolaV01WelaPetals
  P=BlueAlolaV01LushPetals; T=P::T; S=BlueAlolaV01WelaSummit
  TEAM={
    kiawe:[
      [:ARCANINE,0,51,0,:INTIMIDATE,[:CRUNCH,:FLAREBLITZ,:EXTREMESPEED],nil],
      [:TALONFLAME,0,51,0,:FLAMEBODY,[:QUICKATTACK,:FLAMECHARGE,:BRAVEBIRD],nil],
      [:MAROWAK,1,51,0,:CURSEDBODY,[:FLAMEWHEEL,:SHADOWBONE,:BONEMERANG],:FIRIUMZ],
    ],
    david:[[:MAGMAR,0,48,0,:FLAMEBODY,[],nil]],
  }.freeze
  INFO={kiawe:["Kiawe",:ALOLA_V01_KIAWE_PETAL_QA,0,120],
        david:["David",:ALOLA_V01_DAVID_PETAL_QA,0,32]}.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def active?; T.done?(:blue_green) && File.file?("Data/Map6046.rxdata"); end
    def reveal; $game_self_switches[[6046,27,"B"]]=active? == true; end
    def owns?(key)
      return S.owns?(:kiawe) if key==:kiawe
      e=T::X.actor(6046,[62,62],27,[52,10],[52,11],8,"Alola V01: David no desafio da Pétala Vermelha")
      e && e.character_name=="NPC_USUM_Hiker" &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01WelaPetals.david"],[]])
    end
    def fight(key,phase)
      t=T.build_trainer(*INFO.fetch(key),TEAM.fetch(key))
      t.party.first.reset_moves if t && key==:david
      d=T.trainer_battle(key,t,owner:proc { active? && owns?(key) && T.next_step==phase })
      T.step(phase) if d==:won
      d
    end
    def kiawe
      @outcome=:blocked
      return unless active? && owns?(:kiawe)
      return @outcome=:already_received if T.done?(:red)
      if T.next_step==:won_kiawe
        unless invite?
          say("Kiawe: David espera por você. Fale com ele primeiro.")
          return @outcome=:david_first
        end
        @outcome=fight(:kiawe,:won_kiawe)
        say("Kiawe: Agora é a vez de David.") if @outcome==:won
        return @outcome
      end
      return @outcome=:david_next if T.next_step==:won_david
      @outcome=T.petal(:red)
      say("Kiawe: Você merece a Pétala Vermelha. Vá ao Observatório Hokulani.") if @outcome==:received
      @outcome
    end
    def david
      @outcome=:blocked
      return unless active? && owns?(:david)
      return @outcome=:already_received if T.done?(:red)
      if T.next_step==:won_kiawe
        # Kiawe is on the same summit; the original greeting names this showdown.
        $game_self_switches[[6046,27,"A"]]=true
        say("David: Kiawe vai testar você primeiro. Depois da luta, fale comigo de novo.")
        return @outcome=:kiawe_invited
      end
      return @outcome=:kiawe_reward if T.next_step==:red
      return unless T.next_step==:won_david
      @outcome=fight(:david,:won_david)
      say("David: Vitória merecida. Volte a falar com Kiawe.") if @outcome==:won
      @outcome
    end
    def invite?
      active? && $game_self_switches[[6046,27,"A"]]==true
    end
  end
end
