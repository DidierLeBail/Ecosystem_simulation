import numpy as np
from math import *
import matplotlib.pyplot as plt
import random as rd

#le but de cet algo est de développer une IA forte. Pour cela on commence par simuler un écosystème, parce qu'entre autres choses, il s'agit d'un SCRSDV
#(système de complexité en relations et structure divergente).

N = 100 #taille de l'espace dans lequel est simule l'ecosysteme

#capacites speciales : chaque case de self.stat contient le nb de points de competence de l'individu dans la capacite associee a cette case
#liste correspondances : le chiffre est l'indice dans self.stat
#0 | deplacement | l'individu est capable d'atteindre n'importe quelle case dans un certain rayon (en pratique on tire la case au hasard)
#1 | carnivore | l'individu est capable de manger les individus qui ont un degré inférieur de maîtrise de cette capacité, mais il perd la capacite de bouffer de l'herbe
#2 | taille | #la quantite de nourriture absorbee par tour est proportionnelle a la taille, taille = 100 si nb de pts de comptences associes est nul.
#si l'individu est carnivore, il peut attraper toute proie dans un rayon augmentant avec le degre de maitrise de la capacite
#3 | veneneux | l'individu empoisonne ceux qui tentent de le manger, mais meurt aussi en étant mangé
#4 | resistance poison | l'individu peut manger les proies empoisonnees sans mourir (si sa maitrise de resistance poison est plus grande que la maitrise de la proie de poison)
#5 | perception | l'individu percoit les individus autour de lui dans un rayon dependant du degre de maitrise de la capacite

N_cap = 6 #nb de capacites speciales possibles
N_stat = 10 #nb de stats de base
N_nutr = 3 #nb d'elements nutritionnels de base
#dictionnaire listant les noms des capacites speciales et
#les besoins nutritifs requis pour conserver un degre de maitrise egal a 1
#les cles sont les indices des capacites dans self.stat
global capacites_speciales
capacites_speciales = {0: ("deplacement", [2,1,1]), 1: ("carnivore", [3,2,2]), 2: ("taille", [1,2,1]), 3: ("veneneux", [1,1,3]), 4: ("imm_poison", [2,2,1]), 5: ("perception", [2,3,1])}

def single_besoin(bes_elem,deg):
	#renvoie les besoins nutritifs associes aux besoins elementaires bes_elem et au degre de maitrise deg
	return (1+(deg/5)**2)*np.asarray(bes_elem)

def find_indiv(population,num):
	#renvoie l'indice dans population de l'individu d'identifiant num
	g=0; d=len(population)-1; ind=(g+d)//2
	while d-g>1:
		if population[ind].identifiant<num:
			g=ind
		else:
			d=ind
		ind=(g+d)//2
	if population[g].identifiant==num:
		return g
	else:
		return d

def find_zone(n,pos,rayon):
	#renvoie les listes des abscisses et ordonnees a distance de rayon de la position pos pour un tableau carre de taille n
	i_min=pos[0]-rayon; i_max=pos[0]+rayon
	j_min=pos[1]-rayon; j_max=pos[1]+rayon
	I=list(range(i_min,i_max+1)); J=list(range(j_min,j_max+1))
	for k in range(len(I)):
		I[k]=I[k]%n
		J[k]=J[k]%n
	return I,J

def find_case(proba):
	#tire une case avec la distribution de proba donnee par proba array
	s=np.sum(proba)
	if s>0: #normalisation des probabilites si cela est possible
		proba=proba/s
		x=rd.random(); res=0; i=0
		while res<x:
			res+=proba[i]
			i+=1
		return i-1 #on renvoie l'indice de la case selectionnee
	else: #si normalisation impossible on prend une loi uniforme
		return floor(rd.random()*len(proba))

class Individu:
	def __init__(self,pos,stat,num,mana,mana_max):
		self.stat = stat #liste des statistiques de base de l'indiv (analogie RPG)
		self.identifiant = num #numero identifiant l'individu de façon unique parmi les individus encore vivants
		self.PV_max = 100
		self.mana = mana #mana de l'indiv, sous la forme d'une liste d'entiers de taille N_nutr, mana[i] = quantité en élément i
		#le mana sert à employer des capacité spéciales ou des sortilèges ; il est régénéré en ingérant ou synthétisant de la nourriture différenciée
		#deux types de nourriture : différenciée (caractérisée par une composition en divers éléments nutritifs) et indifférenciée (n'a pas de composition)
		#la nourriture indifférenciée est utilisable par tous et permet de rester en vie (analogue des points d'expérience en RPG)
		self.vie = 0.99*self.PV_max
		#la vie d'un individu décroît sans cesse. Lorsqu'un individu mange, il regagne des PV. Plus il a des stat de base élevées, plus sa vie décroît rapidement.
		#moins un individu a de PV, plus il les perd vite (à cause de la faim).
		self.taille = self.stat[2]//2 #taille de l'indiv ; le nb de cases occupées par l'indiv est taille**2 ; la taille influe sur la capacité d'aborption de nourriture,
		#la capacité de stockage, la force et l'allonge de l'indiv
		self.perception = 5*self.stat[5] #determine le rayon de perception sensorielle de indiv (le rayon de perception augmente plus vite que celui de deplacement)
		self.mature = 3 #temps minimum au bout duquel un individu peut se reproduire. La reproduction a alors lieu si l'individu a au moins la moitié de ses PV.
		#si ce n'est pas le cas, elle aura lieu aussitôt qu'il aura retrouvé la moitié de ses PV. Un individu naît avec 99% de ses PV. Les individus se reproduisent par mitose.
		self.PM = 0 #nb de points de maturation
		self.PA = 0 #pts d'action : vaut 1 si l'individu est autorise a agir et 0 sinon
		self.PC = sum(self.stat) #nb total de points de competence
		self.position = pos #cases occupées par l'individu sous forme de liste de couple d'entiers [(i0,j0),(i1,j1)] len(pos) = self.taille[2]**2
		self.poison_status = 0 #0 si indiv est sain, 1 s'il est empoisonne
		self.poison_intensity = 0 #force du poison, egale a la difference entre la capacite poison de l'empoisonneur et la resistance au poison de l'empoisonne
		self.mana_max = mana_max #capacite de stockage de l'indiv

	def faim(self):
		#actualise le nb de PV apres application des degats que perd l'individu a cause de la faim
		#ce nb est fonction des PV restants et du nb total de pts de competence
		self.vie-=(self.PV_max-self.vie)*(1-exp(-self.PC))

	def sustentation(self,population,carte_indiv):
		#actualise le nb de PV et de mana apres repas
		gain_ingere = np.zeros(N_nutr) #gain en substances nutritives
		if self.stat[1]==0:
			bouffe=int(carte_bouffe[self.position]>0)
			carte_bouffe[self.position]-=bouffe
		else:
			rayon=1+round(sqrt(self.taille-100))
			I,J=find_zone(N,self.position,rayon)
			pos_proies=[]
			for i in I:
				for j in J:
					if carte_indiv[i,j]>-1:
						k=find_indiv(population,carte_indiv[i,j])
						if population[k].stat[1]<self.stat[1]:
							pos_proies+=[[i,j,k]]
			if len(pos_proies)>0:
				i=rd.randint(0,len(pos_proies)-1)
				proie_choisie=pos_proies[i]
				carte_indiv[proie_choisie[0],proie_choisie[1]]=-1
				bouffe=1
				gain_ingere+=population[proie_choisie[2]].mana
				test_poison=population[proie_choisie[2]].stat[3]-self.stat[4]
				if test_poison>0: #si la proie est trop empoisonnee pour l'individu
					bouffe=0
					self.poison_status=1
					self.poison_intensity=test_poison
				population.pop(proie_choisie[2])
			else:
				bouffe=0
		self.vie+=(0.99*self.PV_max-self.vie)*(1-exp(-bouffe*self.taille))
		self.mana+=gain_ingere
		return population,carte_indiv


	def coeff_case(self,i,j,population,carte_indiv):
		#renvoie le rapport du nb de proies autour de la case (i,j)
		#et du nb de pred autour de la case (i,j)
		nb_proie=0
		nb_pred=0
		for x in range(-1,2):
			for y in range(-1,2):
				u=(i+x)%N; v=(j+y)%N
				if carte_indiv[u,v]!=-1:
					k=find_indiv(population,carte_indiv[u,v])
					if population[k].stat[1]<self.stat[1]:
						nb_proie+=1
					elif population[k].stat[1]>self.stat[1]:
						nb_pred+=1
		if nb_pred==0:
			return nb_proie*float(self.instinct_0)
		return nb_proie*float(self.instinct_1)/nb_pred

	def new_coeff_case(self,i,j,population,carte_indiv,proie,pred):
		#meme que coeff_case() mais prend en compte le rayon de perception de indiv ainsi que le rayon d'action estime des predateurs
		#renvoie le rapport du nb de proies autour de la case (i,j)
		#et du nb de pred autour de la case (i,j)
		nb_proie=0
		nb_pred=0
		#on commence par compter le nb de proies accessibles depuis la case (i,j)
		rayon_manger=1+round(sqrt(self.taille-100))
		for x in proie:
			if abs(x[0]-i)%N<=rayon_manger and abs(x[1]-j)%N<=rayon_manger:
				nb_proie+=1
		#ensuite on compte le nb de pred que indiv pense a portee d'action de la case (i,j)
		for x in pred:
			if abs(x[0]-i)%N<=self.rayon_danger and abs(x[1]-j)%N<=self.rayon_danger:
				nb_pred+=1
		#on combine ces infos pour calculer le coeff de la case (i,j)
		if nb_pred==0:
			if nb_proie==0:
				return 1 #coeff associe a une case neutre
			return nb_proie*self.instinct_0 #interet d'une case avec proies et sans predateurs
		return nb_proie*self.instinct_1/nb_pred #interet d'une case avec predateurs
		#le cas case sans proies et avec pred est ici de proba zero (a changer eventuellement)

	def deplacement(self,population,carte_indiv):
		#teleporte l'individu sur une case disponible dans un rayon dependant du niveau de maitrise de la capacite deplacement
		#la case est tiree selon une distribution dependant des parametres d'instinct de indiv (et de son environnement)
		rayon=round(sqrt(self.stat[0]))
		I,J=find_zone(N,self.position,rayon)
		rayon_perception=round(sqrt(self.stat[5]))
		Ip,Jp=find_zone(N,self.position,rayon_perception)
		#sans instinct, X = case occupee par l'indiv a l'instant suivant tq X suit une loi uniforme sur les cases dispo
		#avec instinct, X suit une loi non uniforme, caracterisee par des parametres sujets a mutation
		dispo=[]; proba=[]; pred=[]; proie=[]
		#identification des individus percus (classement proie/predateur)
		for i in Ip:
			for j in Jp:
				if carte_indiv[i,j]!=-1:
					k=find_indiv(population,carte_indiv[i,j])
					if population[k].stat[1]<self.stat[1]:
						proie+=[[i,j]]
					elif population[k].stat[1]>self.stat[1]:
						pred+=[[i,j]]
		#identification des cases disponibles
		for i in I:
			for j in J:
				if carte_indiv[i,j]==-1:
					dispo+=[[i,j]]
					proba+=[self.new_coeff_case(i,j,population,carte_indiv,proie,pred)]  #[self.coeff_case(i,j,population,carte_indiv)]
		if len(dispo)>0:
			#sans instinct, X = case occupee par l'indiv a l'instant suivant tq X suit une loi uniforme sur les cases dispo
			#avec instinct, X suit une loi non uniforme, caracterisee par des parametres sujets a mutation
			i=find_case(np.asarray(proba))
			carte_indiv[self.position]=-1
			self.position=tuple(dispo[i])
			carte_indiv[self.position]=self.identifiant
		return carte_indiv

	def mutation(self):
		#renvoie une liste stat comportant une mutation par rapport a self.stat
		#une mutation consiste en l'abaissement ou l'elevation d'une unite du nb de pts de competence d'une capacite tiree au sort
		res=np.copy(self.stat)
		if rd.random()<0.2: #une chance sur 5 de muter
			#mutation des stats
			for i in range(len(self.stat)):
				if res[i]==0:
					res[i]+=1
				elif rd.random()<0.5:
					res[i]-=1
				else:
					res[i]+=1
		return res

	def reproduction(self,population,carte_indiv):
		I,J=find_zone(N,self.position,1)
		indice_place=[]
		for i in I:
			for j in J:
				if carte_indiv[i,j]==-1:
					indice_place+=[(i,j)]
		#choix des positions initiales des entites filles
		#reproduction possible seulement si il y a de la place pour les deux entites filles
		if len(indice_place)>1:
			pos_filles=rd.sample(indice_place,2)
			pos1=pos_filles[0]
			pos2=pos_filles[1]
			#choix des identifiants des entites filles (population est triee par identifiants croissants)
			num1=population[-1].identifiant+1
			num2=num1+1
			stat1,instinct_01,instinct_11,instinct_21=self.mutation()
			stat2,instinct_02,instinct_12,instinct_22=self.mutation()
			fille1=Individu(pos1,stat1,num1,instinct_01,instinct_11,instinct_21)
			fille2=Individu(pos2,stat2,num2,instinct_02,instinct_12,instinct_22)
			carte_indiv[pos1]=num1
			carte_indiv[pos2]=num2
			carte_indiv[self.position]=-1
			i=find_indiv(population,self.identifiant)
			population.pop(i)
			population+=[fille1,fille2] #population est triee par identifiants croissants
		return population,carte_indiv

	def action(self,population,carte_indiv):
		self.faim()
		if self.stat[0]>0:
			carte_indiv=self.deplacement(population,carte_indiv)
		population,carte_indiv=self.sustentation(population,carte_indiv)
		if self.poison_status==1:
			self.vie=-self.poison_intensity #plus le poison est virulent plus indiv prend de degats par tour
			resist=self.taille/100 + self.stat[4] #resistance totale de indiv au poison, issue de sa taille et de la capacite speciale dediee
			if rd.random()<exp(-self.poison_intensity/resist): #plus l'individu est gros et plus sa resistance au poison est elevee, plus indiv a de chances de guerir
				self.poison_status=0
		if self.vie<=0:
			i=find_indiv(population,self.identifiant)
			carte_indiv[population[i].position]=-1
			population.pop(i)
			return population,carte_indiv
		self.PM+=1
		if self.PM>=self.mature:
			if self.vie/self.PV_max>0.5:
				population,carte_indiv=self.reproduction(population,carte_indiv)
		self.PA = 0
		self.carence()
		return population,carte_indiv


#initialement, la population est réduite à un unique individu ne disposant d'aucune capacité spéciale.
population = [Individu((N//2,N//2),[0,0,0,0,0,0],0,0,0,0)] #population triee par identifiants croissants
carte_bouffe = np.ones((N,N)) #une case occupee par un chiffre superieur ou egal a 1 est pleine de bouffe, une case occupee par un 0 est vide
carte_indiv = -np.ones((N,N)) #case occupee par l'identifiant de l'individu present et -1 si pas d'individu
for indiv in population:
	carte_indiv[indiv.position]=indiv.identifiant

def affich():
	#on affiche les endroits vides de bouffe (0), la nourriture (0.5) et les individus (1)
	carte=np.zeros((N,N))
	for i in range(N):
		for j in range(N):
			carte[i,j]=0.5*(carte_bouffe[i,j]>0)
	for indiv in population:
		carte[indiv.position]=1
	plt.figure()
	plt.imshow(carte)
	plt.colorbar()
	plt.show()

#programme principal
duree=20 # duree de la simulation 400
popsize=np.zeros(duree)
#donnees_input contient dans cet ordre taille de l'espace, duree de simulation, proba de mutation des competences, proba de mutation des parametres d'instinct
#donnees_input = np.asarray([N,duree,0.02,0.2])

for t in range(duree):
	popsize[t]=len(population)
	#if t%5==0:
	#	carte_bouffe+=1
	for indiv in population:
		indiv.PA = 1
	liste_num_PA=[]
	for indiv in population:
		if indiv.PA==1:
			liste_num_PA+=[indiv.identifiant]
	s=len(liste_num_PA)
	while s>0:
		indiv=population[find_indiv(population,liste_num_PA[0])]
		population,carte_indiv=indiv.action(population,carte_indiv)
		liste_num_PA=[]
		for indiv in population:
			if indiv.PA==1:
				liste_num_PA+=[indiv.identifiant]
		s=len(liste_num_PA)

affich()

plt.figure()
plt.plot(range(duree),popsize)
plt.xlabel('instant')
plt.ylabel("nb d'individus vivants")
plt.show()

#analyse statistique
def histo(population,c,filepath):
	#affiche l'histogramme de la population d'individus possédant la capacite d'indice c, le critere de classement etant le degre de maitrise de la capacite
	nb_boites=10; X=np.zeros(nb_boites)
	hist=np.zeros(nb_boites)
	xmin=100; xmax=0 #degres de maitrise min et max de la capacite c dans la population
	for indiv in population:
		if indiv.stat[c]<xmin:
			xmin=indiv.stat[c]
		if xmax<indiv.stat[c]:
			xmax=indiv.stat[c]
	dx=(xmax+1-xmin)/(nb_boites-1)
	for i in range(nb_boites):
		X[i]=xmin+i*dx
	for indiv in population:
		i=floor(round((indiv.stat[c]-xmin)/dx))
		hist[i]+=1
	plt.figure()
	plt.plot(X,hist)
	plt.xlabel('degre de maitrise de la capacite '+str(c))
	plt.ylabel("nb d'individus apres "+str(duree)+" instants")
	plt.savefig(filepath+"histo_gene_"+str(c)+".png")
	plt.show()

def histo_instinct(population,c,filepath):
	#affiche l'histogramme de la population totale, le critere de classement etant la valeur du parametre instinct_c
	nb_boites=10; X=np.zeros(nb_boites)
	hist=np.zeros(nb_boites)
	xmin=100; xmax=0 #valeurs min et max de instinct_c dans la population
	if c==0:
		for indiv in population:
			if indiv.instinct_0<xmin:
				xmin=indiv.instinct_0
			if xmax<indiv.instinct_0:
				xmax=indiv.instinct_0
		dx=(xmax+1-xmin)/(nb_boites-1)
		for i in range(nb_boites):
			X[i]=xmin+i*dx
		for indiv in population:
			i=floor(round((indiv.instinct_0-xmin)/dx))
			hist[i]+=1
	else:
		for indiv in population:
			if indiv.instinct_1<xmin:
				xmin=indiv.instinct_1
			if xmax<indiv.instinct_1:
				xmax=indiv.instinct_1
		dx=(xmax+1-xmin)/(nb_boites-1)
		for i in range(nb_boites):
			X[i]=xmin+i*dx
		for indiv in population:
			i=floor(round((indiv.instinct_1-xmin)/dx))
			hist[i]+=1
	plt.figure()
	plt.plot(X,hist)
	plt.xlabel('valeur du parametre instinct_'+str(c))
	plt.ylabel("nb d'individus apres "+str(duree)+" instants")
	plt.savefig(filepath+"histo_instinct_"+str(c)+".png")
	plt.show()

filepath='C:/Users/SWORD/Desktop/didier/prog/images_CRSDV/'