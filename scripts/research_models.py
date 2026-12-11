"""Small matched MLP/GCN models and train-only feature transforms."""
import numpy as np
import torch
from torch import nn

def feature_indices(names,group):
    terrain=[i for i,n in enumerate(names) if not n.startswith('los_')]
    availability=[i for i,n in enumerate(names) if n.startswith('los_') and n.endswith('valid_fraction')]
    if group=='terrain':return terrain
    if group=='terrain_availability':return terrain+availability
    if group=='terrain_insar':return list(range(len(names)))
    raise ValueError(group)

class TrainTransform:
    def fit(self,X):
        with np.errstate(all='ignore'):
            self.median=np.array([np.median(c[np.isfinite(c)]) if np.isfinite(c).any() else 0 for c in X.T])
        filled=np.where(np.isfinite(X),X,self.median)
        self.mean=filled.mean(axis=0);self.scale=filled.std(axis=0)
        self.scale=np.where(self.scale<1e-6,1,self.scale)
        return self
    def transform(self,X):
        return ((np.where(np.isfinite(X),X,self.median)-self.mean)/self.scale).astype('float32')
    def state(self):return {k:getattr(self,k).tolist() for k in ('median','mean','scale')}
    @classmethod
    def from_state(cls,state):
        obj=cls()
        for k,v in state.items():setattr(obj,k,np.array(v))
        return obj

def local_edges(global_edges,node_ids,total_nodes):
    lookup=np.full(total_nodes,-1,dtype='int64');lookup[node_ids]=np.arange(len(node_ids))
    mapped=lookup[global_edges];keep=(mapped>=0).all(axis=0)
    return mapped[:,keep]

def normalized_adjacency(edges,n):
    self_edges=np.arange(n,dtype='int64')
    pairs=np.concatenate([edges,np.stack([self_edges,self_edges])],axis=1)
    degree=np.bincount(pairs[0],minlength=n)
    weights=1/np.sqrt(degree[pairs[0]]*degree[pairs[1]])
    return torch.sparse_coo_tensor(torch.from_numpy(pairs),torch.tensor(weights,dtype=torch.float32),(n,n)).coalesce()

class SmallNet(nn.Module):
    def __init__(self,inputs,hidden=32,dropout=.2,graph=False):
        super().__init__();self.graph=graph
        self.layer1=nn.Linear(inputs,hidden);self.layer2=nn.Linear(hidden,hidden);self.output=nn.Linear(hidden,1)
        self.dropout=nn.Dropout(dropout)
    def forward(self,x,adj=None):
        if self.graph:x=torch.sparse.mm(adj,x)
        h=self.dropout(torch.relu(self.layer1(x)))
        if self.graph:h=torch.sparse.mm(adj,h)
        h=self.dropout(torch.relu(self.layer2(h)))
        return self.output(h).squeeze(1)
